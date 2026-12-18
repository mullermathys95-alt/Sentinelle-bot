
import os
import discord
from discord.ext import commands
from discord import app_commands
from datetime import timedelta

# ========== CONFIGURATION ==========

TOKEN = os.getenv("DISCORD_TOKEN")
STAFF_ROLE_ID = int(os.getenv("STAFF_ROLE_ID", "0"))
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))
PERMISSION_CHANNEL_ID = int(os.getenv("PERMISSION_CHANNEL_ID", "0"))
RECRUITMENT_CHANNEL_ID = int(os.getenv("RECRUITMENT_CHANNEL_ID", "0"))
TICKET_CATEGORY_ID = int(os.getenv("TICKET_CATEGORY_ID", "0"))

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)


def is_staff(member):
    return (
        member.guild_permissions.manage_guild
        or any(role.id == STAFF_ROLE_ID for role in member.roles)
    )


# ========== DEMARRAGE ==========

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Sentinelle connecté : {bot.user}")


# ========== BIENVENUE ==========

@bot.event
async def on_member_join(member):
    channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="👋 Bienvenue !",
            description=f"Bienvenue {member.mention} sur **{member.guild.name}** !",
            color=discord.Color.green()
        )
        await channel.send(embed=embed)


# ========== SERVICE ==========

@bot.tree.command(name="service", description="Prendre ou terminer son service")
@app_commands.choices(action=[
    app_commands.Choice(name="Prendre son service", value="start"),
    app_commands.Choice(name="Terminer son service", value="stop")
])
async def service(interaction: discord.Interaction, action: app_commands.Choice[str]):
    if action.value == "start":
        message = f"🟢 {interaction.user.mention} prend son service."
    else:
        message = f"🔴 {interaction.user.mention} termine son service."

    await interaction.response.send_message(message)


# ========== GESTION DU STAFF ==========

@bot.tree.command(name="ajouter_staff", description="Ajouter un membre au staff")
@app_commands.checks.has_permissions(manage_roles=True)
async def ajouter_staff(interaction: discord.Interaction, membre: discord.Member):
    role = interaction.guild.get_role(STAFF_ROLE_ID)
    if not role:
        await interaction.response.send_message(
            "⚠️ Configure STAFF_ROLE_ID sur Railway.", ephemeral=True
        )
        return

    await membre.add_roles(role, reason=f"Ajout au staff par {interaction.user}")
    await interaction.response.send_message(
        f"👮 {membre.mention} a rejoint le staff."
    )


@bot.tree.command(name="retirer_staff", description="Retirer un membre du staff")
@app_commands.checks.has_permissions(manage_roles=True)
async def retirer_staff(interaction: discord.Interaction, membre: discord.Member):
    role = interaction.guild.get_role(STAFF_ROLE_ID)
    if not role:
        await interaction.response.send_message(
            "⚠️ Configure STAFF_ROLE_ID sur Railway.", ephemeral=True
        )
        return

    await membre.remove_roles(role, reason=f"Retrait par {interaction.user}")
    await interaction.response.send_message(
        f"👮 {membre.mention} a quitté le staff."
    )


# ========== DEMANDES DE PERMISSION ==========

class PermissionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Accepter", style=discord.ButtonStyle.success, emoji="✅")
    async def accept(self, interaction, button):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Réservé au staff.", ephemeral=True)
            return
        await interaction.response.edit_message(
            content=f"✅ Demande acceptée par {interaction.user.mention}.",
            view=None
        )

    @discord.ui.button(label="Refuser", style=discord.ButtonStyle.danger, emoji="❌")
    async def refuse(self, interaction, button):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Réservé au staff.", ephemeral=True)
            return
        await interaction.response.edit_message(
            content=f"❌ Demande refusée par {interaction.user.mention}.",
            view=None
        )


@bot.tree.command(name="permission", description="Demander une permission")
async def permission(interaction: discord.Interaction, motif: str):
    channel = interaction.guild.get_channel(PERMISSION_CHANNEL_ID)
    if not channel:
        await interaction.response.send_message(
            "Salon de permission non configuré.", ephemeral=True
        )
        return

    embed = discord.Embed(
        title="🙋 Demande de permission",
        description=motif,
        color=discord.Color.orange()
    )
    embed.set_footer(text=f"Demandeur : {interaction.user}")

    await channel.send(embed=embed, view=PermissionView())
    await interaction.response.send_message(
        "✅ Ta demande a été envoyée.", ephemeral=True
    )


# ========== SANCTIONS ==========

@bot.tree.command(name="sanction", description="Appliquer une exclusion temporaire")
@app_commands.checks.has_permissions(moderate_members=True)
async def sanction(
    interaction: discord.Interaction,
    membre: discord.Member,
    minutes: app_commands.Range[int, 1, 40320],
    motif: str
):
    await membre.timeout(timedelta(minutes=minutes), reason=motif)
    await interaction.response.send_message(
        f"⚖️ {membre.mention} sanctionné pendant {minutes} minutes.\n"
        f"Motif : {motif}"
    )


# ========== RECRUTEMENT ==========

class RecruitmentModal(discord.ui.Modal, title="Candidature staff"):
    age = discord.ui.TextInput(label="Âge", max_length=3)
    motivation = discord.ui.TextInput(
        label="Pourquoi veux-tu rejoindre le staff ?",
        style=discord.TextStyle.paragraph,
        max_length=1000
    )
    experience = discord.ui.TextInput(
        label="Tes expériences",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=1000
    )

    async def on_submit(self, interaction):
        channel = interaction.guild.get_channel(RECRUITMENT_CHANNEL_ID)
        if not channel:
            await interaction.response.send_message(
                "Salon de recrutement non configuré.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title="📋 Nouvelle candidature",
            color=discord.Color.blue()
        )
        embed.add_field(name="Candidat", value=interaction.user.mention)
        embed.add_field(name="Âge", value=self.age.value)
        embed.add_field(name="Motivation", value=self.motivation.value, inline=False)
        embed.add_field(name="Expérience", value=self.experience.value or "Non renseignée", inline=False)

        await channel.send(embed=embed)
        await interaction.response.send_message(
            "✅ Candidature envoyée !", ephemeral=True
        )


class RecruitmentView(discord.ui.View):
    @discord.ui.button(label="Déposer ma candidature", emoji="📝")
    async def apply(self, interaction, button):
        await interaction.response.send_modal(RecruitmentModal())


@bot.tree.command(name="recrutement", description="Publier le recrutement")
@app_commands.checks.has_permissions(manage_guild=True)
async def recrutement(interaction: discord.Interaction):
    channel = interaction.guild.get_channel(RECRUITMENT_CHANNEL_ID)
    if not channel:
        await interaction.response.send_message(
            "Salon de recrutement non configuré.", ephemeral=True
        )
        return

    embed = discord.Embed(
        title="📋 RECRUTEMENT OUVERT",
        description="Tu souhaites rejoindre notre équipe ?\n"
                    "Clique sur le bouton ci-dessous pour candidater.",
        color=discord.Color.blue()
    )
    await channel.send(embed=embed, view=RecruitmentView())
    await interaction.response.send_message("✅ Annonce publiée !", ephemeral=True)


# ========== TICKETS ==========

@bot.tree.command(name="ticket", description="Créer un ticket privé")
async def ticket(interaction: discord.Interaction):
    category = interaction.guild.get_channel(TICKET_CATEGORY_ID)
    if not isinstance(category, discord.CategoryChannel):
        await interaction.response.send_message(
            "Catégorie de tickets non configurée.", ephemeral=True
        )
        return

    overwrites = {
        interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        ),
        interaction.guild.me: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, manage_channels=True
        )
    }

    staff_role = interaction.guild.get_role(STAFF_ROLE_ID)
    if staff_role:
        overwrites[staff_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        )

    channel = await interaction.guild.create_text_channel(
        name=f"ticket-{interaction.user.name}",
        category=category,
        overwrites=overwrites
    )

    await channel.send(
        f"🎫 Bonjour {interaction.user.mention} !\n"
        "Explique ta demande. Un membre du staff va te répondre."
    )
    await interaction.response.send_message(
        f"✅ Ticket créé : {channel.mention}", ephemeral=True
    )


@bot.tree.command(name="fermer_ticket", description="Fermer le ticket actuel")
async def fermer_ticket(interaction: discord.Interaction):
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message(
            "Cette commande doit être utilisée dans un ticket.", ephemeral=True
        )
        return

    if not is_staff(interaction.user):
        await interaction.response.send_message(
            "⛔ Réservé au staff.", ephemeral=True
        )
        return

    await interaction.response.send_message("🔒 Fermeture du ticket...")
    await interaction.channel.delete()


# ========== ERREURS ==========

@bot.tree.error
async def on_app_command_error(interaction, error):
    message = "⛔ Tu n'as pas les permissions nécessaires."
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


# ========== LANCEMENT ==========

if not TOKEN:
    raise RuntimeError("La variable DISCORD_TOKEN est manquante sur Railway.")

bot.run(TOKEN)
