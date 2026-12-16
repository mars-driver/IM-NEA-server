import socket
import selectors
import cbor2
import time
import server_encryption
from database import database_calls

class Client:
    def __init__(self, new_socket):
        self.__socket = new_socket
        self.__encryption_cipher = None
        self.__user_id = None
        self.__name = None
        self.__current_room_id = None

    def get_socket(self):
        return self.__socket
    def get_encryption_cipher(self):
        return self.__encryption_cipher
    def get_user_id(self):
        return self.__user_id
    def get_name(self):
        return self.__name
    def get_current_room_id(self):
        return self.__current_room_id
    def set_encryption_cipher(self, new_encryption_cipher):
        self.__encryption_cipher = new_encryption_cipher
    def set_user_details(self, new_id, new_name):
        self.__user_id = new_id
        self.__name = new_name
    def set_current_room_id(self, new_room_id):
        self.__current_room_id = new_room_id

class ChatRoom:
    def __init__(self, new_room_id, new_name, new_host):
        self.__room_id = new_room_id
        self.__name = new_name
        self.__host = new_host
        self.__members = []

    def get_room_id(self):
        return self.__room_id
    def get_name(self):
        return self.__name
    def get_host(self):
        return self.__host
    def get_members_objects(self):
        return self.__members
    def get_members_names(self, server_object):
        current_members = self.get_members_objects()  # list of client sockets
        current_usernames = []  # empty list that will contain list of usernames
        for current_socket in current_members:
            current_client_object = server_object.get_clients()[current_socket]  # the current client object
            username = current_client_object.get_name()  # the username of the client object
            current_usernames.append(username)
        return current_usernames
    def add_member(self, new_user):
        self.__members.append(new_user)
    def remove_member(self, old_user):
        self.__members.remove(old_user)

class ChatServer:
    def __init__(self, host, port):
        self.__host = host
        self.__port = port
        self.__socket = None
        self.__clients = {}
        self.__chatrooms = {}
        self.__read_selector = selectors.DefaultSelector()
        self.__write_selector = selectors.DefaultSelector()

    def get_host(self):
        return self.__host
    def get_port(self):
        return self.__port
    def get_socket(self):
        return self.__socket
    def get_clients(self):
        return self.__clients
    def get_chatrooms(self):
        return self.__chatrooms
    def get_read_selector(self):
        return self.__read_selector
    def get_write_selector(self):
        return self.__write_selector
    def set_socket(self, new_socket):
        self.__socket = new_socket
    def add_client(self, client_socket, client_object):
        self.__clients[client_socket] = client_object
    def remove_client(self, client_socket):
        self.__clients.pop(client_socket)
    def add_chatroom(self, room_id, room_object):
        self.__chatrooms[room_id] = room_object
    def add_to_selector(self, selector_type, current_socket, server_function):
        match selector_type:
            case "read":
                self.__read_selector.register(current_socket, selectors.EVENT_READ, server_function)
            case "write":
                self.__write_selector.register(current_socket, selectors.EVENT_WRITE)
            case "both":
                self.__read_selector.register(current_socket, selectors.EVENT_READ, server_function)
                self.__write_selector.register(current_socket, selectors.EVENT_WRITE)
    def remove_from_selectors(self, client_socket):
        self.__read_selector.unregister(client_socket)
        self.__write_selector.unregister(client_socket)

    def get_client_object_from_username(self, client_username):
        """
        attempts to return client object for given username, or returns None if none found
        """
        for client_object in self.__clients.values():
            if client_object.get_name() == client_username:
                return client_object
        else:
            return None

    def init_server(self):
        """
        sets up the initial server information
        """
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.set_socket(server_socket)
        server_socket.bind((self.get_host(), self.get_port()))
        server_socket.listen()
        print(f"Server is listening on port {self.get_port()}...")
        self.add_to_selector("read", server_socket, self.accept_connection)

    def accept_connection(self, server_socket):
        """
        initialises a connection with a new client
        """
        client_socket, address = server_socket.accept()
        print(f"Connected with {str(address)}")
        print("Registering client...")
        client_object = Client(client_socket)
        self.add_client(client_socket, client_object)
        self.add_to_selector("both", client_socket, self.receive_message)

        # exchanging of keys
        with client_socket.makefile("rb") as f:
            key_dict = cbor2.load(f)
        assert key_dict["message_type"] == "-KEY-"
        client_public_key_string = key_dict["client_public_key_string"]
        client_public_key = server_encryption.string_to_key(client_public_key_string)
        server_private_key, server_public_key, signature = server_encryption.initial_connection(client_public_key)
        message_bytes = message_to_bytes("-SERVER-KEYS-", {
            "server_public_key_string": server_encryption.key_to_string(server_public_key),
            "signature": signature
        })
        client_socket.sendall(message_bytes)
        encryption_cipher = server_encryption.generate_cipher(server_private_key, client_public_key)
        client_object.set_encryption_cipher(encryption_cipher)
        print("Encryption key established.")

    def receive_message(self, client_socket):
        """
        attempts to receive a new incoming message to decrypt and return, or returns None if no messages
        """
        client_object = self.get_clients()[client_socket]
        current_user_id = client_object.get_user_id()
        current_user = client_object.get_name()
        message_dict = receive_and_decrypt(client_object)
        message_type = message_dict["message_type"]

        match message_type:

            case "-SIGN-UP-":
                username = message_dict["username"]
                if not database_calls.username_in_db(username):
                    email_address = message_dict["email"]
                    salt = message_dict["salt"]
                    public_key = message_dict["public_key"]
                    user_id = database_calls.add_user(username, email_address, salt, public_key)
                    response_dict = {"outcome": "-SUCCESS-"}
                    client_object.set_user_details(user_id, username)
                    self.set_status(client_object)
                    print("Client signed up with username", username)
                else:
                    response_dict = {"outcome": "-ERROR-"}
                message_bytes = message_to_bytes("-SIGN-UP-RESULT-", response_dict)
                encrypt_and_send(client_object, message_bytes)

            case "-LOG-IN-":
                username = message_dict["username"]
                if database_calls.username_in_db(username):
                    user_dict = database_calls.get_user(username)
                    if not user_dict["locked"]:
                        random_challenge = server_encryption.generate_random_challenge()
                        response_bytes = message_to_bytes("-SALT-", {
                            "salt": user_dict["salt"],
                            "challenge": random_challenge
                        })
                        encrypt_and_send(client_object, response_bytes)
                        response_dict = receive_and_decrypt(client_object)

                        assert response_dict["message_type"] == "-SIGNATURE-"
                        signature = response_dict["signature"]
                        user_public_key = user_dict["public_key"]
                        if server_encryption.verify_client_login(user_public_key, signature, random_challenge):
                            result = "-SUCCESS-"
                            client_object.set_user_details(user_dict["account_id"], username)
                            self.set_status(client_object)
                            print("Client logged in with username", username)
                        else:
                            result = "-FAILURE-"
                        result_bytes = message_to_bytes("-RESULT-", {"result": result})
                        encrypt_and_send(client_object, result_bytes)
                    else:
                        result_bytes = message_to_bytes("-ERROR-", {"outcome": "-LOCKED-"})
                        encrypt_and_send(client_object, result_bytes)
                else:
                    result_bytes = message_to_bytes("-ERROR-", {"outcome": "-NOT-FOUND-"})
                    encrypt_and_send(client_object, result_bytes)

            case "-DM-":
                message_dict["sender_id"] = current_user_id
                message_dict["sender"] = current_user
                recipient_username = message_dict["recipient"]
                recipient_id = database_calls.get_user(recipient_username)["account_id"]
                message_dict["recipient_id"] = recipient_id
                message_dict["time_sent"] = time.time()
                database_calls.add_message(message_dict)
                database_calls.read_messages(recipient_id, current_user_id)
                recipient_object = self.get_client_object_from_username(recipient_username)
                if recipient_object is not None: # if the recipient is currently connected
                    message_bytes = message_to_bytes("-DM-", message_dict)
                    encrypt_and_send(recipient_object, message_bytes)
                    self.send_friends_list(recipient_object)

            case "-TEXT-":
                room_id = client_object.get_current_room_id()
                message_dict["sender"] = client_object.get_name()
                message_dict["time_sent"] = time.time()
                self.broadcast(client_socket, cbor2.dumps(message_dict), room_id)

            case "-LEAVE-ROOM-":
                room_id = client_object.get_current_room_id()
                room_object = self.get_chatrooms()[room_id]
                room_object.remove_member(client_socket)
                members_list = room_object.get_members_names(self)
                message_bytes = message_to_bytes("-DISCONNECT-", {"user": current_user, "members": members_list})
                self.broadcast(client_socket, message_bytes, room_id)
                client_object.set_current_room_id(None)
                for client_object in self.get_clients().values():
                    self.send_chatrooms(client_object)
                print(current_user, "left room", room_id)

            case "-SET-ROOM-ID-":
                room_id = message_dict["room_id"]
                client_object.set_current_room_id(room_id)
                if room_id is not None:
                    room_object = self.get_chatrooms()[room_id]
                    room_object.add_member(client_socket)
                    members_names = room_object.get_members_names(self)
                    message_bytes = message_to_bytes("-JOIN-", {"user": current_user, "members": members_names})
                    self.broadcast(client_socket, message_bytes, room_id)
                for client_object in self.get_clients().values():
                    self.send_chatrooms(client_object)
                print(client_object.get_name(), "joined room", client_object.get_current_room_id())

            case "-GET-ROOM-DETAILS-":
                room_id = client_object.get_current_room_id()
                room_dict = self.get_room_details(room_id)
                message_bytes = message_to_bytes("-ROOM-DETAILS-", {"room_dict": room_dict})
                encrypt_and_send(client_object, message_bytes)

            case "-GET-CHATROOMS-":
                self.send_chatrooms(client_object)

            case "-GET-FRIENDS-":
                self.send_friends_list(client_object)

            case "-GET-MESSAGES-":
                recipient_username = message_dict["recipient"]
                recipient_dict = database_calls.get_user(recipient_username)
                recipient_id = recipient_dict["account_id"]
                recipient_public_key = recipient_dict["public_key"]
                messages = database_calls.get_messages(current_user_id, recipient_id)
                message_bytes = message_to_bytes("-MESSAGES-", {
                    "public_key": recipient_public_key,
                    "messages": messages
                })
                encrypt_and_send(client_object, message_bytes)

            case "-READ-MESSAGES-":
                recipient_username = message_dict["recipient"]
                recipient_dict = database_calls.get_user(recipient_username)
                recipient_id = recipient_dict["account_id"]
                database_calls.read_messages(recipient_id, current_user_id)  # sets all messages sent to the user as read

            case "-ADD-FRIEND-":
                new_friend = message_dict["friend"]
                new_friend_id = database_calls.get_user(new_friend)["account_id"]
                database_calls.add_friend(current_user_id, new_friend_id)
                self.send_friends_list(client_object)
                friend_object = self.get_client_object_from_username(new_friend)
                if friend_object is not None: # if the recipient is currently connected
                    self.send_friends_list(friend_object)
                print(client_object.get_name(), "added", new_friend)

            case "-REMOVE-FRIEND-":
                friend = message_dict["friend"]
                friend_id = database_calls.get_user(friend)["account_id"]
                database_calls.remove_friend(current_user_id, friend_id)
                self.send_friends_list(client_object)
                friend_object = self.get_client_object_from_username(friend)
                if friend_object is not None:  # if the recipient is currently connected
                    self.send_friends_list(friend_object)
                print(client_object.get_name(), "removed", friend)

            case "-ACCEPT-REQUEST-":
                new_friend = message_dict["friend"]
                new_friend_id = database_calls.get_user(new_friend)["account_id"]
                database_calls.accept_friend(new_friend_id, current_user_id)
                self.send_friends_list(client_object)
                friend_object = self.get_client_object_from_username(new_friend)
                if friend_object is not None:  # if the recipient is currently connected
                    self.send_friends_list(friend_object)
                print(client_object.get_name(), "accepted request from", new_friend)

            case "-BLOCK-USER-":
                blocked_user = message_dict["blocked_user"]
                blocked_id = database_calls.get_user(blocked_user)["account_id"]
                database_calls.block_user(current_user_id, blocked_id)
                print(client_object.get_name(), "blocked", blocked_user)

            case _:
                print("other message")
                print(message_dict)

    def set_status(self, client_object):
        """
        updates friend list for all friends
        """
        friends_list, _ = self.get_friends_list(client_object)
        for friend_tuple in friends_list:
            friend_object = self.get_client_object_from_username(friend_tuple[0])
            if friend_object is not None:
                self.send_friends_list(friend_object)

    def get_room_details(self, room_id):
        """
        asks the server for the details for the room with the given id, returns the response
        """
        room = self.get_chatrooms()[room_id]
        current_usernames = room.get_members_names(self)  # list of client sockets
        room_dict = {
            "id": room.get_room_id(),
            "name": room.get_name(),
            "host": room.get_host(),
            "members": current_usernames
        }
        return room_dict

    def send_chatrooms(self, client_object):
        """
        sends the list of chatrooms to the client
        """
        chatrooms_list = []
        for room in self.get_chatrooms().values():  # list of chatroom objects
            room_id = room.get_room_id()
            room_dict = self.get_room_details(room_id)
            chatrooms_list.append(room_dict)
        message_bytes = message_to_bytes("-CHATROOMS-", {"chatrooms": chatrooms_list})
        encrypt_and_send(client_object, message_bytes)

    def get_friends_list(self, client_object):
        """
        fetches the friends list for the requested client from the database
        """
        current_user_id = client_object.get_user_id()
        current_user = client_object.get_name()
        friends_dicts_list = database_calls.get_friends(current_user_id)
        friends_list = []
        pending_list = []
        for friend_dict in friends_dicts_list:
            if friend_dict["accepted"]:
                if friend_dict["sender_id"] == current_user_id:
                    friend_id = friend_dict["recipient_id"]
                    username = friend_dict["recipient"]
                else:
                    friend_id = friend_dict["sender_id"]
                    username = friend_dict["sender"]
                num_unread = database_calls.get_unread_messages(current_user_id, friend_id)
                if self.get_client_object_from_username(username) is not None:
                    status = 1
                else:
                    status = 0
                friends_list.append((username, status, num_unread))
            elif friend_dict["recipient"] == current_user:
                pending_list.append(friend_dict["sender"])
        return friends_list, pending_list

    def send_friends_list(self, client_object):
        """
        sends list for requested user to server
        """
        friends_list, pending_list = self.get_friends_list(client_object)
        message_bytes = message_to_bytes("-FRIENDS-", {
            "friends_list": friends_list,
            "pending_list": pending_list
        })
        encrypt_and_send(client_object, message_bytes)

    def broadcast(self, current_client_socket, message_bytes, room_id):
        """
        sends a message to every connected client other than the current one
        """
        room_object = self.get_chatrooms()[room_id]
        members = room_object.get_members_objects()
        if len(members) > 0:
            for client_socket in members:
                if client_socket is not current_client_socket:
                    client_object = self.get_clients()[client_socket]
                    encrypt_and_send(client_object, message_bytes)

    def run(self):
        """
        runs the server
        """
        self.init_server()
        while True:
            for key, _ in self.get_read_selector().select():
                socket, callback = key.fileobj, key.data
                try:
                    callback(socket)
                except Exception as e:
                    client_object = self.get_clients()[socket]
                    name = client_object.get_name()
                    print(f"socket error for {name}: {e}")
                    room_id = client_object.get_current_room_id()
                    self.remove_from_selectors(socket)
                    self.remove_client(socket)
                    socket.close()
                    self.set_status(client_object)
                    if room_id is not None:
                        room_object = self.get_chatrooms()[room_id]
                        room_object.remove_member(socket)
                        members_list = room_object.get_members_names(self)
                        message_bytes = message_to_bytes("-DISCONNECT-", {"user": name, "members": members_list})
                        self.broadcast(socket, message_bytes, room_id)

def message_to_bytes(message_type, values_dict):
    """
    A function which takes the message type and remaining items as parameters
    and returns the encoded equivalent in bytes
    """
    message_dict = {key: value for key,value in values_dict.items()}
    message_dict["message_type"] = message_type
    message_bytes = cbor2.dumps(message_dict)
    return message_bytes

def encrypt_and_send(client_object, message_bytes):
    """
    Encrypts the given message with the given cipher
    and sends it across the given socket
    """
    client_socket = client_object.get_socket()
    encryption_cipher = client_object.get_encryption_cipher()
    encrypted_message = server_encryption.encrypt_message(message_bytes, encryption_cipher)
    with client_socket.makefile("wb") as f:
        cbor2.dump(encrypted_message, f)

def receive_and_decrypt(client_object):
    """
    Receives a new message from the given socket
    and decrypts it with the given cipher
    Returns the decrypted message dictionary
    """
    client_socket = client_object.get_socket()
    encryption_cipher = client_object.get_encryption_cipher()
    with client_socket.makefile("rb") as f:
        encrypted_message = cbor2.load(f)
    message_bytes = server_encryption.decrypt_message(encrypted_message, encryption_cipher)
    message_dict = cbor2.loads(message_bytes)
    return message_dict

def get_server_address():
    """
    returns the address which the server is currently running on
    """
    hostname = socket.gethostname()
    ip = socket.gethostbyname(hostname)
    return ip