import server

# CONSTANTS
MY_HOST = server.get_server_address()
MY_PORT = 13108

print("Server is running on ip address", MY_HOST)

# SERVER
my_server = server.ChatServer(MY_HOST, MY_PORT)

# TEST ROOMS
my_server.add_chatroom("001", server.ChatRoom("001", "room 1", "admin"))
my_server.add_chatroom("002", server.ChatRoom("002", "room 2", "admin"))
my_server.add_chatroom("003", server.ChatRoom("003", "room 3", "admin"))
#my_server.add_chatroom("004", server.ChatRoom("004", "four extra rooms!", "admin"))

# MAIN PROGRAM
my_server.run()