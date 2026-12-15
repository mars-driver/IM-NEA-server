import sqlite3
import os

os.chdir("..")
os.chdir("database")
current_directory = os.getcwd()

DATABASE_FILE_PATH = os.path.join(current_directory, "database.db")

def username_in_db(username):
    """
    takes username, returns True if matching record found in database and False if not
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("SELECT * FROM account WHERE username = ?;", (username,))
    user_exists = bool(c.fetchone())
    con.close()
    return user_exists

def get_user(username):
    """
    fetches the corresponding record from the database based on the given username
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("SELECT * FROM account WHERE username = ?;", (username,))
    account_id, username, email_address, salt, public_key, locked = c.fetchone()
    con.close()
    values_dict = {
        "account_id": account_id,
        "username": username,
        "salt": salt,
        "public_key": public_key,
        "locked": locked
    }
    return values_dict

def add_user(username, email, salt, public_key):
    """
    takes the given values and inserts a new record into the account table
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    INSERT INTO account (username, email, salt, public_key, locked) 
    VALUES (?, ?, ?, ?, 0)
    RETURNING account_id;
    """,(username, email, salt, public_key))
    account_id = c.fetchone()[0]
    con.commit()
    con.close()
    return account_id

def get_friends(user_id):
    """
    checks for where the id matches the sender or the recipient, and returns the usernames
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    friends_list = []
    c.execute("""
    SELECT sender_id, sender.username, recipient_id, recipient.username, accepted
    FROM friends
    INNER JOIN account sender
    ON friends.sender_id = sender.account_id  
    INNER JOIN account recipient
    ON friends.recipient_id = recipient.account_id  
    WHERE sender_id = ? OR recipient_id = ?;
    """, (user_id, user_id))
    for friend in c.fetchall():
        friend_dict = {
            "sender_id": friend[0],
            "sender": friend[1],
            "recipient_id": friend[2],
            "recipient": friend[3],
            "accepted": friend[4]
        }
        friends_list.append(friend_dict)
    return friends_list

def get_messages(user_id_1, user_id_2):
    """
    returns list of messages where one user is the sender and the other is the recipient, orders chronologically
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    messages_list = []
    c.execute("""
    SELECT sender.username, recipient.username, message, time_sent, read_receipt FROM message
    INNER JOIN account sender
    ON message.sender_id = sender.account_id  
    INNER JOIN account recipient
    ON message.recipient_id = recipient.account_id  
    WHERE (sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?)
    ORDER BY time_sent ASC;
    """,
        (user_id_1, user_id_2, user_id_2, user_id_1))
    for message in c.fetchall():
        message_dict = {
            "sender": message[0],
            "recipient": message[1],
            "content": message[2],
            "time_sent": message[3],
            "read_receipt": message[4]
        }
        messages_list.append(message_dict)
    con.close()
    return messages_list

def get_unread_messages(user_id, friend_id):
    """
    looks up the given ids in the message table and returns number of unread messages sent to the user by the friend
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("SELECT COUNT(*) FROM message WHERE sender_id = ? AND recipient_id = ? AND read_receipt = 0;", (friend_id, user_id))
    num_unread = c.fetchone()[0]
    con.close()
    return num_unread

def add_message(message_dict):
    """
    take in a message dictionary and unpack it, before inserting it as a new record in the message table
    """
    sender_id = message_dict["sender_id"]
    recipient_id = message_dict["recipient_id"]
    message = message_dict["content"]
    time_sent = message_dict["time_sent"]
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    INSERT INTO message (sender_id, recipient_id, message, time_sent, read_receipt) 
    VALUES (?, ?, ?, ?, 0);
    """,(sender_id, recipient_id, message, time_sent))
    con.commit()
    con.close()

def read_messages(sender_id, recipient_id):
    """
    sets all messages sent by sender to recipient as read
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    UPDATE message 
    SET read_receipt = 1
    WHERE sender_id = ? AND recipient_id = ? AND read_receipt = 0;
    """, (sender_id, recipient_id))
    con.commit()
    con.close()

def add_friend(sender_id, recipient_id):
    """
    adds a new friend record to the database
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    INSERT OR REPLACE INTO friends (sender_id, recipient_id, accepted) 
    VALUES (?, ?, 0);
    """, (sender_id, recipient_id))
    con.commit()
    con.close()

def accept_friend(sender_id, recipient_id):
    """
    updates "accepted" field in the friend record to True
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    UPDATE friends
    SET accepted = 1
    WHERE sender_id = ? AND recipient_id = ?;
    """, (sender_id, recipient_id))
    con.commit()
    con.close()

def remove_friend(sender_id, recipient_id):
    """
    removes the record with the given usernames from the friends table
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    DELETE FROM friends
    WHERE (sender_id = ? AND recipient_id = ?) OR (sender_id = ? AND recipient_id = ?);
    """, (sender_id, recipient_id, recipient_id, sender_id))
    con.commit()
    con.close()

def block_user(blocker_id, blocked_id):
    """
    adds a new blocked record to the blocked table
    """
    con = sqlite3.connect(DATABASE_FILE_PATH)
    c = con.cursor()
    c.execute("""
    INSERT OR REPLACE INTO blocked (blocker_id, blocked_id) 
    VALUES (?, ?);
    """,(blocker_id, blocked_id))
    con.commit()
    con.close()