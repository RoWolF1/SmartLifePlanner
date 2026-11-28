(function () {
    const by = id => document.getElementById(id);
    const theme = document.createElement('button'); theme.type = 'button'; theme.className = 'ls-theme-toggle';
    function setTheme(light) { document.body.classList.toggle('ls-day-theme', light); theme.textContent = light ? '☾ Giao diện tối' : '☀ Giao diện sáng'; try { localStorage.setItem('ls31-theme', light ? 'light' : 'dark') } catch { } }
    let light = false; try { light = localStorage.getItem('ls31-theme') === 'light' } catch { } setTheme(light); theme.onclick = () => setTheme(!document.body.classList.contains('ls-day-theme')); document.querySelector('.header > div:last-child')?.prepend(theme);
    if (window.Chart) { Chart.defaults.color = '#aebca8'; Chart.defaults.borderColor = '#58645155'; }
    const original = switchEtmTab; switchEtmTab = function (tab) { original(tab); document.querySelectorAll('[id^="tab-nav-"]').forEach(n => n.classList.toggle('active', n.id === 'tab-nav-' + tab)); const title = document.querySelector('#view-etm-planner .ls-page-title h1'); if (title && ['plan', 'track'].includes(tab)) title.textContent = tab === 'plan' ? 'Kế hoạch dinh dưỡng' : 'Nhật ký ăn uống'; const gen = document.querySelector('[data-ls-click="ls-19"]'); if (gen && ['plan', 'track'].includes(tab)) gen.style.display = tab === 'plan' ? 'inline-flex' : 'none'; };
    const pie = renderMacroPieChart; renderMacroPieChart = function (c, f, p) { const n = Number(by('trackedCaloVal')?.textContent?.replace(/[^0-9]/g, '')); return n === 0 ? pie(0, 0, 0) : pie(c, f, p); };
    const table = by('statHistoryTableBody'); if (table) new MutationObserver(() => { for (const row of table.rows) { const badge = row.cells[3]?.querySelector('.badge'); if (badge && /Thâm hụt|Dư thừa/.test(badge.textContent)) { const n = badge.textContent.match(/\d+/g)?.join('') || '0'; badge.textContent = (badge.textContent.includes('Thâm hụt') ? '−' : '+') + n + ' kcal'; } } }).observe(table, { childList: true, subtree: true });
})();
