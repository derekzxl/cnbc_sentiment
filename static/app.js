let allFeedsData = [];
let currentFeedIndex = 0;

document.addEventListener('DOMContentLoaded', () => {
    fetchFeeds();

    document.getElementById('refresh-btn').addEventListener('click', () => {
        const btn = document.getElementById('refresh-btn');
        btn.disabled = true;
        fetchFeeds();
    });
});

async function fetchFeeds() {
    const content = document.getElementById('feed-content');
    const tabsContainer = document.getElementById('tabs-container');
    const btn = document.getElementById('refresh-btn');

    try {
        const response = await fetch('/api/feeds');
        const data = await response.json();

        if (data.error) throw new Error(data.error);

        allFeedsData = data;
        renderTabs();
        renderActiveFeed();

        btn.disabled = false;
    } catch (err) {
        console.error('Fetch error:', err);
        content.innerHTML = `
            <div class="loading-state">
                <p style="color: #f85149">Error loading feeds: ${err.message}</p>
                <button onclick="fetchFeeds()" class="tab-btn active" style="margin-top: 1rem">Retry</button>
            </div>
        `;
        btn.disabled = false;
    }
}

function renderTabs() {
    const tabsContainer = document.getElementById('tabs-container');
    tabsContainer.innerHTML = '';

    allFeedsData.forEach((feed, index) => {
        const btn = document.createElement('button');
        btn.className = `tab-btn ${index === currentFeedIndex ? 'active' : ''}`;
        btn.innerText = feed.feed_name;
        btn.onclick = () => {
            currentFeedIndex = index;
            renderTabs();
            renderActiveFeed();
        };
        tabsContainer.appendChild(btn);
    });
}

function renderActiveFeed() {
    const content = document.getElementById('feed-content');
    const feed = allFeedsData[currentFeedIndex];
    content.innerHTML = '';

    if (!feed || !feed.articles.length) {
        content.innerHTML = '<div class="loading-state"><p>No articles found in this feed.</p></div>';
        return;
    }

    feed.articles.forEach(article => {
        const sentimentClass = article.sentiment.label.toLowerCase();
        const card = document.createElement('div');
        card.className = `article-card ${sentimentClass}`;

        const adjectivesHtml = article.adjectives.map(adj => `<span class="chip">${adj}</span>`).join('');

        card.innerHTML = `
            <div class="card-header">
                <span class="sentiment-badge ${sentimentClass}">${article.sentiment.label} (${article.sentiment.score})</span>
                <span class="pub-date">${formatDate(article.published)}</span>
            </div>
            <a href="${article.link}" target="_blank" class="title">${article.title}</a>
            <p class="description">${article.description}</p>
            <div class="nlp-section">
                <div class="subject-line">Title Subjects: <strong>${article.title_subjects}</strong></div>
                <div class="subject-line">Description Subjects: <strong>${article.desc_subjects}</strong></div>
                <div class="chips">
                    ${adjectivesHtml}
                </div>
            </div>
        `;
        content.appendChild(card);
    });
}

function formatDate(dateStr) {
    if (!dateStr) return '';
    try {
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    } catch (e) {
        return dateStr;
    }
}
