(async function () {
  const body = document.body;
  const section = body.dataset.section || 'all';
  const root = body.dataset.root || '.';
  const postList = document.getElementById('post-list');
  const yearEl = document.getElementById('year');

  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  const res = await fetch(`${root}/data/posts.json`);
  const posts = await res.json();

  const sorted = posts
    .filter(p => section === 'all' ? true : p.section === section)
    .sort((a, b) => new Date(b.date) - new Date(a.date));

  if (!sorted.length) {
    postList.innerHTML = '<li class="post-item"><p class="post-summary">暂无内容，稍后更新。</p></li>';
    return;
  }

  postList.innerHTML = sorted.map(p => {
    const d = new Date(p.date);
    const dstr = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    const link = `${root}/posts/${p.slug}.html`;
    return `
      <li class="post-item">
        <div class="post-meta">${p.section} · ${dstr}</div>
        <h3 class="post-title"><a href="${link}">${p.title}</a></h3>
        <p class="post-summary">${p.summary}</p>
      </li>
    `;
  }).join('');
})();
