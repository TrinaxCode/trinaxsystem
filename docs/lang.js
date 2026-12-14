/* Offers the page in the visitor's language. It never redirects, and it remembers the answer.
   Loaded before the body, so the notice does not push the page down after it is painted. */
(() => {
  const KEY = 'trinaxsystem-lang';
  const root = document.documentElement;
  const read = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  const save = (value) => { try { localStorage.setItem(KEY, value); } catch { /* Private mode: ask again next time. */ } };

  // Visitors who read neither language get English.
  const browser = (navigator.languages || [navigator.language || '']).map((tag) => tag.slice(0, 2).toLowerCase()).find((tag) => tag === 'es' || tag === 'en') || 'en';
  const wanted = read() || browser;
  root.classList.toggle('offer-language', wanted !== 'none' && wanted !== root.lang);

  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[hreflang]');
    if (link) save(link.hreflang);
    if (event.target.closest('.offer button')) {
      save('none');
      root.classList.remove('offer-language');
      document.querySelector('.mark').focus({ preventScroll: true });
    }
  });
})();
