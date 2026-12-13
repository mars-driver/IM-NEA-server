if __name__ == "__main__":
    import sqlite3

    # define connection and cursor
    connection = sqlite3.connect("database.db")
    cursor = connection.cursor()

    # create tables

    # ACCOUNT TABLE
    create_account = """
    CREATE TABLE IF NOT EXISTS account(
    account_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    email TEXT,
    salt TEXT,
    public_key TEXT,
    locked INTEGER
    )"""
    cursor.execute(create_account)

    # BLOCKED TABLE
    create_blocked = """
    CREATE TABLE IF NOT EXISTS blocked(
    blocker_id INTEGER,
    blocked_id INTEGER,
    PRIMARY KEY (blocker_id, blocked_id),
    FOREIGN KEY (blocker_id) REFERENCES account (account_id),
    FOREIGN KEY (blocked_id) REFERENCES account (account_id)
    )"""
    cursor.execute(create_blocked)

    # FRIENDS TABLE
    create_friends = """
    CREATE TABLE IF NOT EXISTS friends(
    sender_id INTEGER,
    recipient_id INTEGER,
    accepted INTEGER,
    PRIMARY KEY (sender_id, recipient_id),
    FOREIGN KEY (sender_id) REFERENCES account (account_id),
    FOREIGN KEY (recipient_id) REFERENCES account (account_id)
    )"""
    cursor.execute(create_friends)

    # MESSAGE TABLE
    create_message = """
    CREATE TABLE IF NOT EXISTS message(
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER,
    recipient_id INTEGER,
    message TEXT,
    time_sent TEXT,
    read_receipt INTEGER,
    FOREIGN KEY (sender_id) REFERENCES account (account_id),
    FOREIGN KEY (recipient_id) REFERENCES account (account_id)
    )"""
    cursor.execute(create_message)

    # close connection
    connection.commit()
    connection.close()

    # fill database (test data)

    con = sqlite3.connect("database.db")
    c = con.cursor()

    add_accounts = [
        ("existinguser1", "None", "31975e6429893d51f4eeecd793dc4235",
         "9073e7b09c808aa8bc9078ddb7efd045f2ecc0a22d177a1c9d62244fdbfbd617d54984bde0d46af978865d6e62a1a8a7bfec3b8976480e0e6be1d48aa9e0faa3", False),
        ("janeSmith123", "None", "a2597646e630b7905301ed9495f55796",
         "bd5ab98f71ee923a3a22cc80a0ca925e4c9bb68516cf59448c46f6e225d20f75bfc1303fa6eaa3bd3207e6d059f3beefda33f95e057d38b4583c137d4172212d", True),
        ("marsjdriver", "marsjdriver+im_nea@gmail.com", "eff83ac16979a3737bc1d0501a9b6a73",
         "d8b50b288444f1fcd8fbe3c38257130ef83b55855030ae60036055e45a1d22359719ee37503dda7bb6bd0350837063d59fff001192b17b22a2d425c8d4d8c264", False),
    ]

    add_friends = [
        (1, 3, 1),
        (2, 1, 0)
    ]

    c.executemany("INSERT INTO account (username, email, salt, public_key, locked) VALUES(?, ?, ?, ?, ?)", add_accounts)
    c.executemany("INSERT INTO friends (sender_id, recipient_id, accepted) VALUES(?, ?, ?)", add_friends)

    con.commit()
    con.close()