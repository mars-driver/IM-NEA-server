import server

# CONSTANTS
HOMEHOST = "192.168.1.122"
SCHOOLHOST = "10.56.83.181"
LOCALHOST = "127.0.0.1"
GRANNYHOST = "192.168.1.138"
MARSHOST = "10.58.50.14"
MY_PORT = 13108

currenthost = HOMEHOST

host = server.get_server_address()
print("Server is running on ip address", host)
assert host == currenthost

# SERVER
my_server = server.ChatServer(currenthost, MY_PORT)

# TEST ROOM
my_server.add_chatroom("001", server.ChatRoom("001", "room 1", "admin"))
my_server.add_chatroom("002", server.ChatRoom("002", "room 2", "admin"))
my_server.add_chatroom("003", server.ChatRoom("003", "room 3", "admin"))
#my_server.add_chatroom("004", server.ChatRoom("004", "four extra rooms!", "admin"))

# MAIN PROGRAM
my_server.run()