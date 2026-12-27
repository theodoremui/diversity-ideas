const slides = [...document.querySelectorAll('.slide')], where = document.getElementById('where'), notes = document.getElementById('notes');
let at = 0;
function go(i, push = true) {
  at = Math.max(0, Math.min(slides.length - 1, i));
  slides.forEach((s, k) => { s.classList.toggle('on', k === at); s.setAttribute('aria-hidden', k !== at); });
  where.textContent = `${at + 1} / ${slides.length}`;
  document.getElementById('prev').disabled = at === 0;
  document.getElementById('next').disabled = at === slides.length - 1;
  if (push) { try { history.replaceState(null, '', '#' + (at + 1)); } catch (e) { /* some viewers block this */ } }
}
function toggleNotes() { const on = document.body.classList.toggle('shownotes'); notes.setAttribute('aria-pressed', on); }
document.getElementById('prev').addEventListener('click', () => go(at - 1));
document.getElementById('next').addEventListener('click', () => go(at + 1));
notes.addEventListener('click', toggleNotes);
document.addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const onButton = e.target.closest && e.target.closest('button,a');
  if (e.key === 'ArrowRight' || e.key === 'PageDown' || (e.key === ' ' && !onButton)) { e.preventDefault(); go(at + 1); }
  else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); go(at - 1); }
  else if (e.key === 'Home') go(0);
  else if (e.key === 'End') go(slides.length - 1);
  else if (e.key.toLowerCase() === 'n') toggleNotes();
});
window.addEventListener('hashchange', () => go((parseInt(location.hash.slice(1), 10) || 1) - 1, false));
go((parseInt(location.hash.slice(1), 10) || 1) - 1, false);
