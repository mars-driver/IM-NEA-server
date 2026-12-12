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
    username TEXT,
    email TEXT,
    double_hashed_password TEXT,
    salt TEXT,
    public_key TEXT,
    locked INTEGER
    )"""
    cursor.execute(create_account)

    # BLOCKED TABLE
    create_blocked = """
    CREATE TABLE IF NOT EXISTS blocked(
    blocker TEXT,
    blocked TEXT,
    PRIMARY KEY (blocker, blocked),
    FOREIGN KEY (blocker) REFERENCES account (username),
    FOREIGN KEY (blocked) REFERENCES account (username)
    )"""
    cursor.execute(create_blocked)

    # FRIENDS TABLE
    create_friends = """
    CREATE TABLE IF NOT EXISTS friends(
    sender TEXT,
    recipient TEXT,
    accepted INTEGER,
    PRIMARY KEY (sender, recipient),
    FOREIGN KEY (sender) REFERENCES account (username),
    FOREIGN KEY (recipient) REFERENCES account (username)
    )"""
    cursor.execute(create_friends)

    # MESSAGE TABLE
    create_message = """
    CREATE TABLE IF NOT EXISTS message(
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT,
    recipient TEXT,
    message TEXT,
    time_sent TEXT,
    read_receipt INTEGER,
    FOREIGN KEY (sender) REFERENCES account (username),
    FOREIGN KEY (recipient) REFERENCES account (username)
    )"""
    cursor.execute(create_message)

    # close connection
    connection.commit()
    connection.close()

    # fill database (test data)

    con = sqlite3.connect("database.db")
    c = con.cursor()

    add_accounts = [
        ("existinguser1", "None", "460623bf715bfc5ca871e91bdfbfe90bdf745dd4f4eb10cd02418e237a143efe",
                                 "31975e6429893d51f4eeecd793dc4235", "9073e7b09c808aa8bc9078ddb7efd045f2ecc0a22d177a1c9d62244fdbfbd617d54984bde0d46af978865d6e62a1a8a7bfec3b8976480e0e6be1d48aa9e0faa3", False),
        ("janeSmith123", "None", "3212bd7ab91e82ec1f7bd84036e7b70fc8de30893bf6e33b9a6fcc05b8afc7e7",
                                "a2597646e630b7905301ed9495f55796", "bd5ab98f71ee923a3a22cc80a0ca925e4c9bb68516cf59448c46f6e225d20f75bfc1303fa6eaa3bd3207e6d059f3beefda33f95e057d38b4583c137d4172212d", True),
        ("marsjdriver", "marsjdriver+im_nea@gmail.com", "f2d610bb7d523a2b0c75d099c616b23f9d7e1699dbe76d921fb6787cf806fbe4",
                               "eff83ac16979a3737bc1d0501a9b6a73", "d8b50b288444f1fcd8fbe3c38257130ef83b55855030ae60036055e45a1d22359719ee37503dda7bb6bd0350837063d59fff001192b17b22a2d425c8d4d8c264", False),
    ]

    add_friends = [
        ("marsjdriver", "existinguser1", 1),
        ("janeSmith123", "existinguser1", 0)
    ]

    c.executemany("INSERT INTO account (username, email, double_hashed_password, salt, public_key, locked) VALUES(?, ?, ?, ?, ?, ?)", add_accounts)
    c.executemany("INSERT INTO friends (sender, recipient, accepted) VALUES(?, ?, ?)", add_friends)

    con.commit()
    con.close()