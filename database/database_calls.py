import sqlite3

def username_in_db(username):
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("SELECT * FROM account WHERE username = ?;", (username,))
    user_exists = bool(c.fetchone())
    con.close()
    return user_exists

def get_user(username):
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("SELECT * FROM account WHERE username = ?;", (username,))
    account_id, username, email_address, double_hashed_password, salt, public_key, locked = c.fetchone()
    con.close()
    values_dict = {
        "username": username,
        "double_hashed_password": double_hashed_password,
        "salt": salt,
        "public_key": public_key,
        "locked": locked
    }
    return values_dict

def add_user(username, email, double_hashed_password, salt, public_key):
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    INSERT INTO account (username, email, double_hashed_password, salt, public_key, locked) 
    VALUES (?, ?, ?, ?, ?, False);
    """,(username, email, double_hashed_password, salt, public_key))
    con.commit()
    con.close()
    add_friend("marsjdriver", username)

def get_friends(username):
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    friends_list = []
    c.execute("""
    SELECT sender, recipient, accepted 
    FROM friends 
    WHERE sender = ? OR recipient = ?;
    """, (username,username))
    for friend in c.fetchall():
        friend_dict = {
            "sender": friend[0],
            "recipient": friend[1],
            "accepted": friend[2]
        }
        friends_list.append(friend_dict)
    return friends_list

def get_messages(username_a, username_b):
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    messages_list = []
    c.execute(
        "SELECT * FROM message WHERE (sender = ? AND recipient = ?) OR (sender = ? AND recipient = ?);",
        (username_a, username_b, username_b, username_a))
    for message in c.fetchall():
        message_dict = {
            "sender": message[1],
            "recipient": message[2],
            "content": message[3],
            "time_sent": message[4],
            "read_receipt": message[5]
        }
        messages_list.append(message_dict)
    con.close()
    return messages_list

def add_message(message_dict):
    sender = message_dict["sender"]
    recipient = message_dict["recipient"]
    message = message_dict["content"]
    time_sent = message_dict["time_sent"]
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    INSERT INTO message (sender, recipient, message, time_sent, read_receipt) 
    VALUES (?, ?, ?, ?, False);
    """,(sender, recipient, message, time_sent))
    con.commit()
    con.close()

def read_messages(sender, recipient):
    """
    sets all messages sent by sender to recipient as read
    """
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    UPDATE message 
    SET read_receipt = True 
    WHERE sender = ? AND recipient = ?;
    """, (sender, recipient))
    con.commit()
    con.close()

def add_friend(sender, recipient):
    """
    adds a new friend record to the database
    """
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    INSERT OR REPLACE INTO friends (sender, recipient, accepted) 
    VALUES (?, ?, False);
    """, (sender, recipient))
    con.commit()
    con.close()

def accept_friend(sender, recipient):
    """
    updates "accepted" field in the friend record to True
    """
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    UPDATE friends
    SET accepted = True
    WHERE sender = ? AND recipient = ?;
    """, (sender, recipient))
    con.commit()
    con.close()

def remove_friend(sender, recipient):
    """
    removes the record with the given usernames from the friends table
    """
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    DELETE FROM friends
    WHERE (sender = ? AND recipient = ?) OR (sender = ? AND recipient = ?);
    """, (sender, recipient, recipient, sender))
    con.commit()
    con.close()

def block_user(blocker, blocked):
    """
    adds a new blocked record to the blocked table
    """
    con = sqlite3.connect("C:\\Users\miran\PycharmProjects\IM_NEA_prototypes\database\database.db")
    c = con.cursor()
    c.execute("""
    INSERT INTO blocked (blocker, blocked) 
    VALUES (?, ?);
    """,(blocker, blocked))
    con.commit()
    con.close()