import os
import json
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




# ========== CONFIGURATION INTERACTIVE (PANNEAU /config) ==========

CONFIG_FILE = "sentinelle_config.json"

CONFIG_ITEMS = {
    "anti_nuke": ("Anti-Nuke", "Protections"),
    "anti_bot": ("Anti-Bot", "Protections"),
    "anti_spam": ("Anti-spam", "Protections"),
    "anti_lien": ("Anti-lien", "Protections"),
    "captcha": ("Captcha", "Qui entre"),
    "invitations": ("Invitations", "Qui entre"),
    "bienvenue": ("Bienvenue", "Qui entre"),
    "tag_serveur": ("Tag serveur", "Qui entre"),
    "permissions": ("Permissions", "Qui entre"),
    "sanctions": ("Sanctions", "Modération"),
    "logs": ("Journaux", "Modération"),
    "equipe": ("Équipe", "Modération"),
    "tickets": ("Tickets", "Salons et confort"),
    "niveaux": ("Niveaux", "Communauté"),
    "commandes_perso": ("Commandes personnalisées", "Communauté"),
    "vocal": ("Vocal", "Communauté"),
}

def load_all_configs():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_all_configs(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

def get_guild_config(guild_id):
    all_configs = load_all_configs()
    config = all_configs.get(str(guild_id), {})
    return {key: bool(config.get(key, False)) for key in CONFIG_ITEMS}

def save_guild_config(guild_id, config):
    all_configs = load_all_configs()
    all_configs[str(guild_id)] = config
    save_all_configs(all_configs)

def make_config_embed(guild, config, selected_key=None):
    embed = discord.Embed(
        title="⚙️ Configuration de Sentinelle",
        description=(
            "Choisis un réglage dans le menu, puis utilise le bouton "
            "**Activer / Désactiver**.\n"
            "Les réglages sont enregistrés dans le fichier de configuration."
        ),
        color=discord.Color.blurple()
    )

    categories = {}
    for key, (label, category) in CONFIG_ITEMS.items():
        categories.setdefault(category, []).append(
            f"{'✅ Activé' if config.get(key, False) else '❌ Désactivé'} — **{label}**"
        )

    for category, lines in categories.items():
        embed.add_field(name=category, value="\n".join(lines), inline=False)

    if selected_key in CONFIG_ITEMS:
        embed.set_footer(text=f"Réglage sélectionné : {CONFIG_ITEMS[selected_key][0]}")
    else:
        embed.set_footer(text=f"Serveur : {guild.name} • Sélectionne un réglage ci-dessous")

    return embed


class SentinelleConfigView(discord.ui.View):
    def __init__(self, guild):
        super().__init__(timeout=600)
        self.guild_id = guild.id
        self.guild = guild
        self.config = get_guild_config(guild.id)
        self.selected_key = None

        options = [
            discord.SelectOption(
                label=label,
                value=key,
                description=category
            )
            for key, (label, category) in CONFIG_ITEMS.items()
        ]
        self.setting_select = discord.ui.Select(
            placeholder="Choisir un réglage à modifier...",
            min_values=1,
            max_values=1,
            options=options
        )
        self.setting_select.callback = self.select_setting
        self.add_item(self.setting_select)

    async def select_setting(self, interaction: discord.Interaction):
        self.selected_key = self.setting_select.values[0]
        await interaction.response.edit_message(
            embed=make_config_embed(self.guild, self.config, self.selected_key),
            view=self
        )

    @discord.ui.button(
        label="Activer / Désactiver",
        style=discord.ButtonStyle.primary,
        emoji="🔁",
        row=1
    )
    async def toggle_setting(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild_id != self.guild_id:
            await interaction.response.send_message(
                "Ce panneau appartient à un autre serveur.", ephemeral=True
            )
            return

        if not self.selected_key:
            await interaction.response.send_message(
                "Choisis d'abord un réglage dans le menu.", ephemeral=True
            )
            return

        self.config[self.selected_key] = not self.config.get(self.selected_key, False)
        save_guild_config(self.guild_id, self.config)

        await interaction.response.edit_message(
            embed=make_config_embed(self.guild, self.config, self.selected_key),
            view=self
        )

    @discord.ui.button(
        label="Actualiser",
        style=discord.ButtonStyle.secondary,
        emoji="🔄",
        row=1
    )
    async def refresh_panel(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.config = get_guild_config(self.guild_id)
        await interaction.response.edit_message(
            embed=make_config_embed(self.guild, self.config, self.selected_key),
            view=self
        )


@bot.tree.command(name="config", description="Ouvrir le panneau de configuration de Sentinelle")
@app_commands.checks.has_permissions(manage_guild=True)
async def config_panel(interaction: discord.Interaction):
    if interaction.guild is None:
        await interaction.response.send_message(
            "Cette commande doit être utilisée dans un serveur.", ephemeral=True
        )
        return

    view = SentinelleConfigView(interaction.guild)
    await interaction.response.send_message(
        embed=make_config_embed(interaction.guild, view.config),
        view=view,
        ephemeral=True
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
