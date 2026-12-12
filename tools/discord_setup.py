#!/usr/bin/env python3
"""Sets up the Last Glyph Discord server: roles, categories, channels, welcome posts and an invite.

Run by .github/workflows/discord-setup.yml. The bot token comes from the DISCORD_BOT_TOKEN
secret and is never printed. Safe to run again: anything that already exists is left alone.

  python3 tools/discord_setup.py check   # look only: list the server's channels and roles
  python3 tools/discord_setup.py build   # create what's missing and print the invite link
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://discord.com/api/v10"
TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
SITE = "https://lastglyph.com"
CYAN, PINK, VIOLET = 0x43E8FF, 0xFF4FD8, 0xB28CFF

# permission bits, see https://discord.com/developers/docs/topics/permissions
KICK, BAN, MANAGE_CHANNELS, MANAGE_GUILD = 1 << 1, 1 << 2, 1 << 4, 1 << 5
VIEW_AUDIT_LOG, VIEW, SEND, MANAGE_MESSAGES = 1 << 7, 1 << 10, 1 << 11, 1 << 13
MENTION_EVERYONE, CONNECT, MUTE, MOVE = 1 << 17, 1 << 20, 1 << 22, 1 << 24
MANAGE_ROLES, MANAGE_THREADS, PUBLIC_THREADS = 1 << 28, 1 << 34, 1 << 35
PRIVATE_THREADS, SEND_IN_THREADS, TIMEOUT = 1 << 36, 1 << 38, 1 << 40

MOD_PERMS = KICK | BAN | MANAGE_MESSAGES | VIEW_AUDIT_LOG | MUTE | MOVE | MANAGE_THREADS | TIMEOUT
DEV_PERMS = MOD_PERMS | MANAGE_CHANNELS | MANAGE_GUILD | MANAGE_ROLES | MENTION_EVERYONE
READ_ONLY = SEND | PUBLIC_THREADS | PRIVATE_THREADS | SEND_IN_THREADS

ROLES = [("Dev", PINK, DEV_PERMS), ("Mod", CYAN, MOD_PERMS), ("Tester", VIOLET, 0)]

# category, who can post, [(channel, type 0=text 2=voice, topic)]
LAYOUT = [
    ("INFO", "read-only", [
        ("announcements", 0, "News about Last Glyph: launch, events and big updates."),
        ("rules", 0, "Please read before you post."),
        ("patch-notes", 0, "What changed in each update."),
    ]),
    ("COMMUNITY", "open", [
        ("general", 0, "Talk about anything Last Glyph."),
        ("high-scores", 0, "Show off your best runs. Screenshots welcome."),
        ("screenshots", 0, "Cool moments, ships and galaxies."),
    ]),
    ("SUPPORT", "open", [
        ("bug-reports", 0, "Something broke? Tell us here. Use the pinned template."),
        ("suggestions", 0, "Ideas to make the game better."),
    ]),
    ("TESTERS", "private", [
        ("tester-chat", 0, "For closed-test players only."),
    ]),
    ("VOICE", "open", [
        ("Lounge", 2, None),
    ]),
]

# Discord's starter channels in a new server: reuse them instead of leaving duplicates
DEFAULT_RENAMES = {("general", 2): "Lounge", ("lobby", 2): "Lounge",
                   ("clips-and-highlights", 0): "screenshots"}
DEFAULT_CATEGORIES = {"text channels", "voice channels"}
# anything else left in a starter category moves here (voice rooms to VOICE, the rest to COMMUNITY)
LEFTOVER_HOME = {2: "VOICE", 0: "COMMUNITY"}


class ApiError(Exception):
    pass


def api(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    for _ in range(8):
        req = urllib.request.Request(API + path, data=data, method=method)
        req.add_header("Authorization", "Bot " + TOKEN)
        req.add_header("User-Agent", f"DiscordBot ({SITE}, 1.0)")
        req.add_header("X-Audit-Log-Reason", "Last Glyph server setup")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw = e.read()
            if e.code == 429:
                time.sleep(float(json.loads(raw or b"{}").get("retry_after", 1)) + 0.25)
                continue
            raise ApiError(f"Discord said {e.code} to {method} {path.split('?')[0]}: "
                           f"{raw.decode(errors='replace')[:300]}") from None
    raise ApiError("Discord kept rate-limiting, try again in a minute.")


def fail(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def same(a, b):
    return a.strip().lower() == b.strip().lower()


def show(channels, roles, gid):
    kinds = {0: "#", 2: "voice ", 4: "", 5: "#", 13: "stage ", 15: "forum "}
    cats = sorted((c for c in channels if c["type"] == 4), key=lambda c: c["position"])
    loose = [c for c in channels if c["type"] != 4 and not c.get("parent_id")]
    print("\nChannels:")
    for c in sorted(loose, key=lambda c: c["position"]):
        print(f"  {kinds.get(c['type'], '?')}{c['name']}")
    for cat in cats:
        print(f"  [{cat['name']}]")
        kids = [c for c in channels if c.get("parent_id") == cat["id"]]
        for c in sorted(kids, key=lambda c: (c["type"] == 2, c["position"])):
            print(f"    {kinds.get(c['type'], '?')}{c['name']}")
    print("Roles (top first):")
    for r in sorted(roles, key=lambda r: -r["position"]):
        if r["id"] != gid:
            print(f"  {r['name']}{'  (bot)' if r.get('managed') else ''}")


def overwrites(kind, gid, role):
    def ow(target, allow=0, deny=0):
        return {"id": target, "type": 0, "allow": str(allow), "deny": str(deny)}
    if kind == "read-only":
        return [ow(gid, deny=READ_ONLY), ow(role["Dev"], allow=SEND), ow(role["Mod"], allow=SEND)]
    if kind == "private":
        return [ow(gid, deny=VIEW | CONNECT)] + [ow(role[n], allow=VIEW | CONNECT)
                                                  for n in ("Tester", "Mod", "Dev")]
    return []


def posts(ch):
    """The bot's first message in each channel, as embeds. ch maps channel name -> id."""
    def emb(title, text, color=CYAN, footer=None):
        e = {"title": title, "description": text, "color": color}
        if footer:
            e["footer"] = {"text": footer}
        return {"embeds": [e]}

    return {
        "announcements": (emb(
            "Welcome to Last Glyph",
            "Last Glyph is a space typing shooter. Type the words on the enemy ships to shoot "
            "them down, pick upgrade cards, unleash attacks and survive twenty galaxies.\n\n"
            "**Coming soon to Google Play.**\n\n"
            f"🌐 Website: {SITE}\n"
            f"📜 Please read <#{ch['rules']}> first\n"
            f"💬 Say hi in <#{ch['general']}>\n"
            f"🐞 Found a bug? Post it in <#{ch['bug-reports']}>"), False),
        "rules": (emb(
            "Server rules",
            "**1.** Be kind. No hate, harassment or bullying.\n"
            "**2.** Keep it safe for everyone 13+. No adult, gory or shocking content.\n"
            "**3.** No spam, ads or self-promotion.\n"
            "**4.** Don't share cheats or exploits. Found one? Report it in "
            f"<#{ch['bug-reports']}>.\n"
            "**5.** Keep personal info private, yours and everyone else's.\n"
            "**6.** Use the right channel for each topic.\n"
            "**7.** Follow Discord's Terms of Service and Community Guidelines.",
            PINK, "Mods may remove posts or members that break these rules."), False),
        "bug-reports": (emb(
            "How to report a bug",
            "Copy this, fill it in and post it here:\n"
            "```\nDevice:\nAndroid version:\nWhat happened:\nHow to make it happen again:\n```"
            "Screenshots or a short video help a lot. Thank you!"), True),
        "suggestions": (emb(
            "Share your ideas",
            "One idea per message, please. React 👍 to the ideas you like, "
            "so we can see what players want most."), True),
        "high-scores": (emb(
            "Post your best runs",
            "Share a screenshot of your score and the galaxy you reached. "
            "Keep it real: no edited screenshots."), True),
        "tester-chat": (emb(
            "Welcome, testers!",
            "Thank you for helping test Last Glyph before launch. Chat about the test build "
            f"here. Bugs go in <#{ch['bug-reports']}>, so nothing gets lost.", VIOLET), True),
    }


def build(gid, guild, me):
    roles = api("GET", f"/guilds/{gid}/roles")
    role = {}
    print("\nRoles:")
    for name, color, perms in ROLES:
        r = next((r for r in roles if same(r["name"], name)), None)
        if r:
            print(f"  = {name} already there")
        else:
            r = api("POST", f"/guilds/{gid}/roles", {"name": name, "color": color,
                                                     "permissions": str(perms), "hoist": True})
            print(f"  + {name}")
        role[name] = r["id"]

    try:  # the owner shows up as Dev
        api("PUT", f"/guilds/{gid}/members/{guild['owner_id']}/roles/{role['Dev']}")
        print("  + gave the Dev role to the server owner")
    except ApiError as e:
        print(f"  ! could not give the owner the Dev role: {e}")

    channels = api("GET", f"/guilds/{gid}/channels")
    ch, order = {}, []
    print("\nChannels:")
    for cat_name, kind, kids in LAYOUT:
        ows = overwrites(kind, gid, role)
        cat = next((c for c in channels if c["type"] == 4 and same(c["name"], cat_name)), None)
        if cat:
            print(f"  = [{cat_name}] already there")
        else:
            cat = api("POST", f"/guilds/{gid}/channels",
                      {"name": cat_name, "type": 4, "permission_overwrites": ows})
            channels.append(cat)
            print(f"  + [{cat_name}]")
        order.append(cat["id"])
        for name, ctype, topic in kids:
            c = next((c for c in channels if c["type"] == ctype and same(c["name"], name)), None)
            if not c:  # reuse a starter channel, e.g. the "Lobby" voice channel becomes Lounge
                olds = [o for (o, t), new in DEFAULT_RENAMES.items()
                        if t == ctype and same(new, name)]
                c = next((c for o in olds for c in channels
                          if c["type"] == ctype and same(c["name"], o)), None)
                if c:
                    old = c["name"]
                    c = api("PATCH", f"/channels/{c['id']}", {"name": name})
                    print(f"    ~ renamed {old} to {name}")
            if c and c.get("parent_id") != cat["id"]:
                api("PATCH", f"/channels/{c['id']}",
                    {"parent_id": cat["id"], "permission_overwrites": ows})
                c["parent_id"] = cat["id"]
                print(f"    ~ moved {name} into [{cat_name}]")
            elif c:
                print(f"    = {name} already there")
            else:
                body = {"name": name, "type": ctype, "parent_id": cat["id"],
                        "permission_overwrites": ows}
                if topic:
                    body["topic"] = topic
                c = api("POST", f"/guilds/{gid}/channels", body)
                channels.append(c)
                print(f"    + {name}")
            ch[name] = c["id"]
            order.append(c["id"])

    # move other starter channels out of the starter categories, then remove those once empty
    channels = api("GET", f"/guilds/{gid}/channels")
    starter = {c["id"] for c in channels
               if c["type"] == 4 and c["name"].lower() in DEFAULT_CATEGORIES}
    homes = {name: next(c for c in channels if c["type"] == 4 and same(c["name"], name))
             for name in LEFTOVER_HOME.values()}
    for c in channels:
        if c.get("parent_id") in starter and c["type"] in LEFTOVER_HOME:
            home = homes[LEFTOVER_HOME[c["type"]]]
            api("PATCH", f"/channels/{c['id']}",
                {"parent_id": home["id"], "permission_overwrites": []})
            c["parent_id"] = home["id"]
            print(f"    ~ moved {c['name']} into [{home['name']}]")
    for c in channels:
        if c["type"] == 4 and c["name"].lower() in DEFAULT_CATEGORIES \
                and not any(k.get("parent_id") == c["id"] for k in channels):
            api("DELETE", f"/channels/{c['id']}")
            print(f"  - removed empty default category [{c['name']}]")

    # put categories and channels in the planned order
    try:
        pos, cats = [], [i for i in order if i in {c["id"] for c in channels if c["type"] == 4}]
        pos += [{"id": cid, "position": n} for n, cid in enumerate(cats)]
        for _, _, kids in LAYOUT:
            pos += [{"id": ch[name], "position": n} for n, (name, _, _) in enumerate(kids)]
        api("PATCH", f"/guilds/{gid}/channels", pos)
    except ApiError as e:
        print(f"  ! could not sort channels: {e}")

    print("\nPosts:")
    for name, (msg, pin) in posts(ch).items():
        mine = [m for m in api("GET", f"/channels/{ch[name]}/messages?limit=50")
                if m["author"]["id"] == me["id"]]
        if mine:
            print(f"  = #{name} already has the bot's post")
            continue
        m = api("POST", f"/channels/{ch[name]}/messages", msg)
        print(f"  + #{name}")
        if pin:
            try:
                api("PUT", f"/channels/{ch[name]}/messages/pins/{m['id']}")
            except ApiError:
                try:
                    api("PUT", f"/channels/{ch[name]}/pins/{m['id']}")
                except ApiError as e:
                    print(f"    ! could not pin: {e}")

    inv = api("POST", f"/channels/{ch['rules']}/invites",
              {"max_age": 0, "max_uses": 0, "unique": False})
    url = f"https://discord.gg/{inv['code']}"
    print(f"\nINVITE (never expires): {url}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### Discord invite\n{url}\n")
    return url


def main():
    mode = (sys.argv[1] if len(sys.argv) > 1 else "check").strip().lower()
    if mode not in ("check", "build"):
        fail("mode must be check or build")
    if not TOKEN:
        fail("The DISCORD_BOT_TOKEN secret is missing in this repo's Actions secrets.")
    try:
        me = api("GET", "/users/@me")
        guilds = api("GET", "/users/@me/guilds")
        print(f"Bot: {me['username']}")
        want = os.environ.get("GUILD_ID", "").strip()
        if want:
            guilds = [g for g in guilds if g["id"] == want]
        if not guilds:
            fail("The bot isn't in your server yet. Open its invite link, pick the server, "
                 "press Authorize, then run this again.")
        if len(guilds) > 1:
            fail("The bot is in more than one server: " + ", ".join(g["name"] for g in guilds))
        gid = guilds[0]["id"]
        guild = api("GET", f"/guilds/{gid}")
        print(f"Server: {guild['name']}  (icon {'set' if guild.get('icon') else 'not set'})")
        if mode == "build":
            build(gid, guild, me)
        show(api("GET", f"/guilds/{gid}/channels"), api("GET", f"/guilds/{gid}/roles"), gid)
    except ApiError as e:
        fail(str(e))


if __name__ == "__main__":
    main()
