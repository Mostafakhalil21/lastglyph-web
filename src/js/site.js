// Page behaviour that isn't 3D: sections rising into view, the trailer player and the
// patch-note filters. Everything shows even if this or the 3D never runs.
{
  // sections rise in as they come into view (only hidden once this script is running)
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.documentElement.classList.add('anim');
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) e.target.classList.add('in'); }), {threshold: 0.12});
    document.querySelectorAll('.rise').forEach(el => io.observe(el));
  }

  // "AVAILABLE NOW" types itself like a word in the game, holds, glitches out and types again
  const soon = document.querySelector('.soon-txt');
  if (soon && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const word = soon.textContent, wait = ms => new Promise(r => setTimeout(r, ms));
    const line = document.createElement('span'), caret = document.createElement('b');
    soon.classList.add('typing');  // keeps the pill the full word's width while it types
    soon.setAttribute('role', 'img');  // read as "Available now", not letter by letter
    soon.replaceChildren(line);
    (async () => {
      for (;;) {
        soon.classList.remove('out');
        line.replaceChildren(caret);
        await wait(380);
        for (let k = 0; k < word.length; k++) {
          const ch = document.createElement('i');
          ch.textContent = word[k];
          ch.className = 'hit' + (k > word.indexOf(' ') ? ' p' : '');
          line.insertBefore(ch, caret);
          await wait(word[k] === ' ' ? 60 : 75 + Math.random() * 85);
        }
        await wait(3600);
        soon.classList.add('out');
        await wait(420);
      }
    })();
  }

  // trailer: the big play button over the video
  const video = document.getElementById('video'), player = document.getElementById('player');
  if (video && player) {
    const big = player.querySelector('.bigplay');
    big.addEventListener('click', () => { video.play().catch(() => {}); });
    video.addEventListener('play', () => player.classList.add('playing'));
    video.addEventListener('pause', () => { if (!video.seeking) player.classList.remove('playing'); });
    video.addEventListener('ended', () => player.classList.remove('playing'));
    video.addEventListener('contextmenu', ev => ev.preventDefault());  // no 'save video' menu
  }

  // patch notes: show only one kind of change
  const versions = document.getElementById('versions');
  if (versions) {
    const chips = [...document.querySelectorAll('.chip')], empty = document.getElementById('empty');
    chips.forEach(chip => chip.addEventListener('click', () => {
      const want = chip.dataset.filter;
      chips.forEach(c => c.setAttribute('aria-pressed', String(c === chip)));
      let shown = 0;
      versions.querySelectorAll('article').forEach(v => {
        let any = false;
        v.querySelectorAll('.row').forEach(r => { const ok = want === 'all' || r.dataset.tag === want; r.hidden = !ok; any ||= ok; });
        v.hidden = !any;
        shown += any;
      });
      empty.style.display = shown ? 'none' : 'block';
    }));
  }
}
