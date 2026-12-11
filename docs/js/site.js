// Page behaviour that isn't 3D: sections rising into view, the trailer player and the
// patch-note filters. Everything shows even if this or the 3D never runs.
{
  // sections rise in as they come into view (only hidden once this script is running)
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.documentElement.classList.add('anim');
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) e.target.classList.add('in'); }), {threshold: 0.12});
    document.querySelectorAll('.rise').forEach(el => io.observe(el));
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
