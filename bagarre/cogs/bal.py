from datetime import datetime
import re
from discord import ApplicationContext, SlashCommandGroup, Bot, ui, Embed, Colour, Permissions, SelectOption, Interaction, ButtonStyle, Option, PartialEmoji, InputTextStyle, guild_only
from discord.ext.commands import CommandError, CheckFailure
from discord.ext import commands, tasks

from bagarre.logsetup import setupLogger
from bagarre.cogs.balDBManager import BalDB

class NoBalPerms(CheckFailure):
  pass

class UnknownBalName(CheckFailure):
  pass

logger = setupLogger(__name__)
db = BalDB()

def extract_user_id(mention: str) -> int | None:
    match = re.fullmatch(r"<@!?(\d+)>", mention)
    if match:
        return int(match.group(1))
    return None

class BalEmbed(Embed):
  def __init__(self, bal_name, description, owner_id, amount):
    self.bal_name = bal_name
    self.description = description
    self.owner_id = owner_id
    self.amount = amount

    super().__init__(
      colour=Colour.blue(),
      description=description,
      title=f"__**{bal_name}**__",
    )

    self.add_field(
      name = "Balance",
      value = f"Montant: {amount}",
      inline = False
    )

    # self.add_field(
    #   name = "Users",
    #   value = "",
    #   inline = False
    # )

class Bal(commands.Cog):
  def __init__(self, bot: Bot):
    self.bot = bot
    self.checkuploop.start()

  def cog_unload(self):
    self.checkuploop.cancel()

  @tasks.loop(hours=24)
  async def checkuploop(self):
    pass

  @checkuploop.before_loop
  async def before_checkup(self):
    await db.checkup()


  bal = SlashCommandGroup(
    name="bal",
    description="Bal managment commands",
    default_member_permissions=Permissions.none()
  )

  @bal.command(
    name = "create",
  )
  @guild_only()
  async def create(
    self,
    ctx: ApplicationContext,
    bal_name: str,
    description: str,
    amount: int
  ):
    bal = await db.get_bal(bal_name)
    if bal:
      await ctx.respond("Qqun a deja un bal avec ce nom", ephemeral = True)
      return

    user_id = ctx.user.id
    await db.create_bal(bal_name, description, user_id, amount)
    await db.create_perm(bal_name, user_id, True, True, True)
    await ctx.respond(embed = BalEmbed(bal_name, description, user_id, amount))


  @bal.command(
    name = "show"
  )
  @guild_only()
  async def show(
    self,
    ctx: ApplicationContext,
    bal_name: str
  ):
    bal = await db.get_bal(bal_name)
    if not bal:
      raise UnknownBalName()
    bal_name, description, owner_id, amount = bal
    await ctx.respond(embed = BalEmbed(bal_name, description, owner_id, amount))


  @bal.command(
    name = "edit"
  )
  @guild_only()
  async def add(
    self,
    ctx: ApplicationContext,
    bal_name: str,
    operation: str
  ):
    bal = await db.get_bal(bal_name)
    if not bal:
      raise UnknownBalName()
    bal_name, description, owner_id, amount = bal

    user_id = ctx.user.id
    perms = await db.get_perm(bal_name, user_id)
    if not perms:
      raise NoBalPerms()
    bal_name, user_id, ajouter, take, admin = perms

    if not re.fullmatch(r"^[+-]?\d+$", operation):
      await ctx.respond("operation invalide", ephemeral = True)
      return

    if operation.startswith("+"):
      if not ajouter:
        raise NoBalPerms()
      amount += int(operation[1:])
    elif operation.startswith("-"):
      if not take:
        raise NoBalPerms()
      amount -= int(operation[1:])
    else:
      if not (ajouter and take):
        raise NoBalPerms()
      amount = int(operation)
    await db.change_bal_amount(bal_name, amount)

    await ctx.respond(embed = BalEmbed(bal_name, description, owner_id, amount))

  @bal.command(
    name = "set_perm",
  )
  @guild_only()
  async def set_perm(
    self,
    ctx: ApplicationContext,
    bal_name: str,
    user: str,
    ajouter: bool,
    take: bool,
    admin: bool
  ):
    bal = await db.get_bal(bal_name)
    if not bal:
      raise UnknownBalName()

    user_id = ctx.user.id
    perms = await db.get_perm(bal_name, user_id)
    if not perms:
      raise NoBalPerms()
    bal_name, user_id, user_ajouter, user_take, user_admin = perms

    if not user_admin:
      raise NoBalPerms()

    user_id_target = extract_user_id(user)
    if not user_id_target:
      await ctx.respond("Utilisateur invalide", ephemeral=True)
      return

    await db.create_perm(bal_name, user_id_target, ajouter, take, admin)
    await ctx.respond(f"{user} perms on ete changes pour le bal {bal_name}: ajouter {ajouter} take {take } admin {admin}", ephemeral = True)

  async def cog_command_error(self, ctx: ApplicationContext, error: CommandError):
    match error:
      case NoBalPerms():
        await ctx.send("Tu n'as pas les permissions de faire ca")
      case UnknownBalName():
        await ctx.send("Il n'y a pas de bal avec ce nom")
      case _:
        raise error



def setup(bot:Bot):
  logger.info("[~~]Loading Bal...")
  bot.add_cog(Bal(bot))
  logger.info("[OK] Bal loaded")
