import aiosqlite
from datetime import datetime
from bagarre.logsetup import setupLogger

logger = setupLogger(__name__)

# bal.db:
# Bals(balName, description, ownerID, amount)
# Perms(balName, userID, ajouter, take, admin)
# Logs(balName, userID, amount, reason, time)

class BalDB:
  def __init__(self, db_path: str = "db/bal.db"):
    self.db_path = db_path

  async def checkup(self):
    async with aiosqlite.connect(self.db_path) as db:
      logger.info("[~~] SQLite bal.db checkup...")
      await db.execute("""
CREATE TABLE IF NOT EXISTS Bals (
  balName TEXT PRIMARY KEY,
  description TEXT,
  ownerID INTEGER,
  amount INTEGER
);
      """)
      await db.execute("""
CREATE TABLE IF NOT EXISTS Perms (
  balName TEXT,
  userID INTEGER,
  ajouter BOOLEAN,
  take BOOLEAN,
  admin BOOLEAN,
  PRIMARY KEY (balName, userID)
);
      """)
      await db.execute("""
CREATE TABLE IF NOT EXISTS Logs (
  logID INTEGER PRIMARY KEY AUTOINCREMENT,
  balName TEXT,
  userID INTEGER,
  amount INTEGER,
  reason TEXT,
  time DATETIME
);
      """)
      await db.commit()
    logger.info("[OK] SQLite bal.db checkup completed")


  async def create_bal(
    self,
    bal_name: str,
    description: str,
    owner_id: int,
    amount: int,
  ):
    async with aiosqlite.connect(self.db_path) as db:
      await db.execute(
        "INSERT INTO Bals (balName, description, ownerID, amount) VALUES (?, ?, ?, ?)",
        (bal_name, description, owner_id, amount)
      )
      await db.commit()
      logger.info(f"[DB] Created bal: {bal_name} owned by {owner_id}")

  async def change_bal_amount(
    self,
    bal_name: str,
    amount: int,
  ):
    async with aiosqlite.connect(self.db_path) as db:
      await db.execute(
        "UPDATE Bals SET amount = ? WHERE balName = ?",
        (amount, bal_name)
      )
      await db.commit()
      logger.info(f"[DB] Changed bal {bal_name} value to {amount}")


  async def get_bal(
    self,
    bal_name: str
  ):
    async with aiosqlite.connect(self.db_path) as db:
      cursor = await db.execute(
        "SELECT * FROM Bals WHERE balName = ?",
        (bal_name,)
      )
      bal = await cursor.fetchone()
      if not bal:
        return None
      bal_name, description, owner_id, amount = bal
      return (bal_name, description, owner_id, amount)

  async def remove_bal(
    self,
    bal_name: str
  ) -> bool:
    async with aiosqlite.connect(self.db_path) as db:
      cursor = await db.execute(
        "DELETE FROM Bals WHERE balName = ?",
        (bal_name,)
      )
      await db.commit()
      if cursor.rowcount == 0:
        logger.warning(f"[DB] Bal not found to be removed: {bal_name}")
        return False
      else:
        logger.info(f"[DB] RBal removed: {bal_name}")
        return True


  async def create_perm(
    self,
    bal_name: str,
    user_id: int,
    ajouter: bool,
    take: bool,
    admin: bool,
  ):
    async with aiosqlite.connect(self.db_path) as db:
      await db.execute(
        "INSERT INTO Perms (balName, userID, ajouter, take, admin) VALUES (?, ?, ?, ?, ?)",
        (bal_name, user_id, ajouter, take, admin)
      )
      await db.commit()
      logger.info(f"[DB] Created perm for {user_id} to bal {bal_name}")


  async def get_perm(
    self,
    bal_name: str,
    user_id: int
  ):
    async with aiosqlite.connect(self.db_path) as db:
      cursor = await db.execute(
        "SELECT * FROM Perms WHERE balName = ? AND userID = ?",
        (bal_name, user_id)
      )
      perm = await cursor.fetchone()
      if not perm:
        return None
      bal_name, user_id, ajouter, take, admin = perm
      return (bal_name, user_id, ajouter, take, admin)

  async def remove_perm(
    self,
    bal_name: str,
    user_id: int
  ) -> bool:
    async with aiosqlite.connect(self.db_path) as db:
      cursor = await db.execute(
        "DELETE FROM Perms WHERE balName = ? AND userID = ?",
        (bal_name, user_id)
      )
      await db.commit()
      if cursor.rowcount == 0:
        logger.warning(f"[DB] Perm not found to be removed: user {user_id}, bal {bal_name}")
        return False
      else:
        logger.info(f"[DB] Perm removed: user {user_id}, bal {bal_name}")
        return True


  async def create_log(
    self,
    bal_name: str,
    user_id: int,
    amount: int,
    reason: str,
    time: datetime
  ):
    async with aiosqlite.connect(self.db_path) as db:
      time_str = time.isoformat(sep=" ")
      await db.execute(
        "INSERT INTO Logs (balName, userID, amount, reason, time) VALUES (?, ?, ?, ?, ?)",
        (bal_name, user_id, amount, reason, time_str)
      )
      await db.commit()
      logger.info(f"[DB] Created log: {bal_name} owned by {user_id}")


  async def get_logs(
    self,
    bal_name: str,
  ):
    async with aiosqlite.connect(self.db_path) as db:
      cursor = await db.execute(
        "SELECT * FROM Logs WHERE balName = ?",
        (bal_name, )
      )
      return await cursor.fetchall()
