"""Writes mockups/a.html, b.html, c.html: one page template, three 3D scenes (a.js, b.js, c.js)."""
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mockups")
PLAY = "https://play.google.com/store/apps/details?id=com.primesoftwarestudio.lastglyph"
DISCORD = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.865-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.74 19.74 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.058a.082.082 0 0 0 .031.056 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.874-1.295 1.226-1.994a.076.076 0 0 0-.042-.106 13.1 13.1 0 0 1-1.872-.892.077.077 0 0 1-.008-.128c.126-.094.252-.192.372-.291a.074.074 0 0 1 .078-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.009c.12.099.246.198.373.292a.077.077 0 0 1-.007.128 12.3 12.3 0 0 1-1.873.891.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.029 19.84 19.84 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.182 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z"/></svg>')
PLAYICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#00d7fe" d="M3.6 2.3 13.2 12l-9.6 9.7a1.6 1.6 0 0 1-.6-1.3V3.6c0-.5.2-1 .6-1.3z"/>'
            '<path fill="#00f076" d="m16.6 8.6-3.4 3.4-9.6-9.7c.4-.3 1-.4 1.6-.1z"/>'
            '<path fill="#ff3a44" d="m16.6 15.4-11.4 6.4c-.6.3-1.2.2-1.6-.1l9.6-9.7z"/>'
            '<path fill="#ffd500" d="m20.3 10.6-3.7-2-3.4 3.4 3.4 3.4 3.7-2.1c1-.6 1-2.1 0-2.7z"/></svg>')

MOCKS = {
    "a": ("Hangar", "#ff4fd8", "#43e8ff",
          "The hero ship floats in a glowing hangar ring with letters orbiting it; scrolling turns it and enemy ships fly in."),
    "b": ("Warp run", "#43e8ff", "#ff4fd8",
          "You ride behind the hero ship at warp speed while it types the words on incoming enemies and shoots them down."),
    "c": ("Event horizon", "#ffb347", "#b98bff",
          "A black hole with a burning disk swallows letters while ships orbit it; scrolling dives the camera through the disk."),
}

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Last Glyph site, mockup {L}: {NAME}</title>
<meta name="claude:search" content="A mockup of the Last Glyph game website, direction {L}: {NAME}. {DESC} The page has a sticky nav with a Discord button and a Google Play button, a trailer in a phone-shaped player, patch notes with NEW, BUFF, NERF, REMOVED and FIX tags, and devlog cards. Dark space look with neon glow, like a mobile game launch site.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Exo+2:ital,wght@1,700;1,800;1,900&family=Inter:wght@400;600;700;800&display=swap">
<link rel="stylesheet" href="site.css">
<style>:root{{--accent:{A1};--accent2:{A2}}}</style>
<script type="importmap">{{"imports":{{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"}}}}</script>
</head>
<body>
<canvas id="bg" aria-hidden="true"></canvas>
<div class="loading" id="load" style="transform:scaleX(.08)"></div>
<header class="nav"><div class="wrap">
  <a class="brand" href="#top"><img src="icon.png" alt=""><span>Last Glyph</span></a>
  <nav class="links" aria-label="Sections"><a href="#game">Game</a><a href="#trailer">Trailer</a><a href="#patch">Patch notes</a><a href="#devlog">Devlog</a></nav>
  <a class="icon-btn" href="#discord" aria-label="Join our Discord" title="Discord">{DISCORD}</a>
  <a class="play" href="{PLAY}">{PLAYICON}<span><small>GET IT ON</small><b>Google Play</b></span></a>
</div></header>
<main id="top">
  <section class="band hero"><div class="wrap">
    <img class="logo" src="logo.png" alt="Last Glyph">
    <p class="tag">Type the words on the enemy ships to shoot them down. Twenty galaxies, and it only gets faster.</p>
    <div class="ctas">
      <a class="play" href="{PLAY}">{PLAYICON}<span><small>GET IT ON</small><b>Google Play</b></span></a>
      <a class="ghost" href="#trailer"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M7 4v16l13-8z"/></svg>Watch the trailer</a>
    </div>
    <div class="scrollhint"><i></i>Scroll to fly</div>
  </div></section>
  <div class="spacer"></div>
  <section class="band" id="game"><div class="wrap"><div class="panel rise side">
    <h2>Every word is a shot.</h2>
    <p class="lead">Enemy ships pour in, each carrying a word. Type it and your ship fires. Chain words for combos, pick upgrade cards between waves, and call in attacks when the swarm gets thick.</p>
    <div class="feats">
      <div class="feat"><b>20</b><span>galaxies, each with its own words and music</span></div>
      <div class="feat"><b>27</b><span>upgrade cards to build every run your way</span></div>
      <div class="feat"><b>NOVA</b><span>plus Thunder, Black hole, Wingman and Rewind attacks</span></div>
    </div>
  </div></div></section>
  <div class="spacer"></div>
  <section class="band" id="trailer"><div class="wrap panel rise trailer">
    <div>
      <h2>See it move.</h2>
      <p class="lead">One minute of real gameplay, with the game's own music. Play it here, open it full screen, or download it.</p>
      <div class="vbar">
        <button class="ghost" type="button"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2.4" d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>Full screen</button>
        <button class="ghost" type="button"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2.4" d="M12 4v11m-5-5 5 5 5-5M5 20h14"/></svg>Download</button>
      </div>
      <p class="note">In the mockup the player is a picture; the new trailer is made after you pick a look.</p>
    </div>
    <div class="phone"><img src="shot1.jpg" alt="Last Glyph gameplay: typing a word to shoot an enemy"><button class="bigplay" type="button" aria-label="Play the trailer"><svg viewBox="0 0 24 24"><path d="M6 4v16l14-8z"/></svg></button></div>
  </div></section>
  <section class="band" id="patch"><div class="wrap panel rise">
    <h2>Patch notes</h2>
    <div class="patch">
      <div class="ver"><b>1.0.3</b><span>11 December 2026</span></div>
      <div class="row"><span class="pill p-new">NEW</span><span>Gem packs in the Shop: buy gems on Google Play and spend them on gem ships.</span></div>
      <div class="row"><span class="pill p-new">NEW</span><span>Bought gems show at once, with a waiting note while Google Play works.</span></div>
      <div class="row"><span class="pill p-buff">BUFF</span><span>Thunder chains to one more enemy.</span></div>
      <div class="row"><span class="pill p-nerf">NERF</span><span>Black hole pulls for 1 second less.</span></div>
      <div class="row"><span class="pill p-gone">REMOVED</span><span>The old practice mode.</span></div>
      <div class="row"><span class="pill p-fix">FIX</span><span>The leaderboard no longer jumps when a name is long.</span></div>
    </div>
    <p class="note">The first two lines are real; the rest are examples to show each tag.</p>
  </div></section>
  <section class="band" id="devlog"><div class="wrap rise">
    <h2>Devlog</h2>
    <div class="posts">
      <a class="post" href="#devlog"><img src="shot6.jpg" alt=""><div><span>Dec 11, 2026 · Art</span><h3>Building every ship in Blender</h3></div></a>
      <a class="post" href="#devlog"><img src="shot3.jpg" alt=""><div><span>Dec 9, 2026 · Design</span><h3>How the attacks were tuned</h3></div></a>
      <a class="post" href="#devlog"><img src="shot7.jpg" alt=""><div><span>Dec 5, 2026 · News</span><h3>Twenty galaxies, twenty soundtracks</h3></div></a>
    </div>
    <p class="note">Sample posts.</p>
  </div></section>
</main>
<footer class="band" id="discord"><div class="wrap">
  <span>&copy; 2026 Prime Software Studio</span>
  <a href="https://legal.lastglyph.com/privacy/">Privacy</a><a href="https://legal.lastglyph.com/terms/">Terms</a><a href="https://legal.lastglyph.com/support/">Support</a>
  <span>Discord link comes when the server is ready</span>
</div></footer>
<div class="mock">Mockup {L} · {NAME}</div>
<script type="module" src="{l}.js"></script>
</body>
</html>
"""

for l, (name, a1, a2, desc) in MOCKS.items():
    html = PAGE.format(L=l.upper(), l=l, NAME=name, A1=a1, A2=a2, DESC=desc, PLAY=PLAY, DISCORD=DISCORD, PLAYICON=PLAYICON)
    open(os.path.join(HERE, l + ".html"), "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", l + ".html")
