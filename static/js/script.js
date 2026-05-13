// Handle mobile menu toggle.
const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");

if (menuToggle && navLinks) {
    menuToggle.addEventListener("click", () => {
        navLinks.classList.toggle("open");
    });

    // Close menu when any link is clicked on mobile.
    navLinks.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => navLinks.classList.remove("open"));
    });
}

// App dashboard sidebar (mobile): works on all logged-in pages.
(function initAppSidebar() {
    const menuBtn = document.getElementById("dashMenu");
    const sidebar = document.getElementById("dashSidebar");
    if (!menuBtn || !sidebar) {
        return;
    }
    menuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
    sidebar.querySelectorAll(".dash-nav a").forEach((link) => {
        link.addEventListener("click", () => sidebar.classList.remove("open"));
    });
})();

// Enable smooth scrolling for in-page anchor links.
document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
    anchor.addEventListener("click", (event) => {
        const targetId = anchor.getAttribute("href");
        if (!targetId || targetId === "#") {
            return;
        }

        const target = document.querySelector(targetId);
        if (!target) {
            return;
        }

        event.preventDefault();
        target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
});

// Animate KPI counters when section is visible.
const counters = document.querySelectorAll(".counter");

function formatValue(value, decimals, format) {
    if (format === "comma") {
        return Math.round(value).toLocaleString();
    }
    return Number(value).toFixed(decimals);
}

function runCounter(counter) {
    const target = Number(counter.dataset.target || 0);
    const suffix = counter.dataset.suffix || "";
    const decimals = Number(counter.dataset.decimals || 0);
    const format = counter.dataset.format || "";
    const duration = 1400;
    const startTime = performance.now();

    function update(now) {
        const progress = Math.min((now - startTime) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = target * eased;
        counter.textContent = `${formatValue(current, decimals, format)}${suffix}`;

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
}

const observer = new IntersectionObserver(
    (entries, obs) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                runCounter(entry.target);
                obs.unobserve(entry.target);
            }
        });
    },
    { threshold: 0.4 }
);

counters.forEach((counter) => observer.observe(counter));

// Reveal animated sections when they enter viewport.
const autoRevealSelectors = ".feature-card, .kpi-card, .chart-card, .testimonial-card, .hero-visual";
document.querySelectorAll(autoRevealSelectors).forEach((element) => element.classList.add("reveal"));
const revealElements = document.querySelectorAll(".reveal");
const revealObserver = new IntersectionObserver(
    (entries, obs) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add("visible");
                obs.unobserve(entry.target);
            }
        });
    },
    { threshold: 0.2 }
);

revealElements.forEach((element) => revealObserver.observe(element));

// Interactive dashboard widget controls.
const widgetButtons = document.querySelectorAll(".widget-btn");
const widgetContent = document.getElementById("widgetContent");
const widgetMessages = {
    trend: "Positive sentiment trend remains stable with strong recovery in post-purchase journeys.",
    channels: "Email and in-app feedback channels currently drive the highest-quality customer insights.",
    alerts: "Three high-priority alerts detected: delayed responses, billing friction, and onboarding drop-off."
};

if (widgetButtons.length > 0 && widgetContent) {
    widgetButtons.forEach((button) => {
        button.addEventListener("click", () => {
            widgetButtons.forEach((btn) => btn.classList.remove("active"));
            button.classList.add("active");
            const key = button.dataset.widget;
            widgetContent.textContent = widgetMessages[key] || widgetMessages.trend;
        });
    });
}

// Dashboard page rendering (dataset-driven).
function formatNumber(value) {
    return Number(value || 0).toLocaleString();
}

function initDashboard() {
    const data = window.DASHBOARD_DATA;
    if (!data || !data.kpis || !data.charts) {
        return;
    }

    const k = data.kpis;
    const setText = (id, text) => {
        const el = document.getElementById(id);
        if (el) el.textContent = text;
    };

    setText("generatedAt", `Generated: ${data.generated_at || "--"}`);
    setText("kpiTotal", formatNumber(k.total));
    setText("kpiPositive", formatNumber(k.positive?.count));
    setText("kpiPositiveSub", `${k.positive?.pct ?? 0}%`);
    setText("kpiNeutral", formatNumber(k.neutral?.count));
    setText("kpiNeutralSub", `${k.neutral?.pct ?? 0}%`);
    setText("kpiNegative", formatNumber(k.negative?.count));
    setText("kpiNegativeSub", `${k.negative?.pct ?? 0}%`);

    const recentContainer = document.getElementById("recentFeedback");
    if (recentContainer && Array.isArray(data.recent_feedback)) {
        recentContainer.innerHTML = "";
        data.recent_feedback.forEach((row) => {
            const sentiment = (row.sentiment || "neutral").toLowerCase();
            const badgeText = sentiment === "positive" ? "🙂" : sentiment === "negative" ? "🙁" : "😐";
            const item = document.createElement("div");
            item.className = "dash-item";
            item.innerHTML = `
                <div class="dash-badge ${sentiment}">${badgeText}</div>
                <div>
                    <p>"${(row.text || "").replaceAll('"', '\\"')}"</p>
                    <div class="dash-meta">${row.platform || "Unknown"} • Rating: ${row.rating || 0}/5 • Response: ${row.response_time_hours || 0}h</div>
                </div>
            `;
            recentContainer.appendChild(item);
        });
    }

    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { labels: { color: "#b7c3e6" } }
        },
        scales: {
            x: { ticks: { color: "#b7c3e6" }, grid: { color: "rgba(255,255,255,0.06)" } },
            y: { ticks: { color: "#b7c3e6" }, grid: { color: "rgba(255,255,255,0.06)" } }
        }
    };

    const trendEl = document.getElementById("trendChart");
    if (trendEl) {
        new Chart(trendEl, {
            type: "line",
            data: {
                labels: data.charts.trend.labels,
                datasets: [
                    { label: "Positive", data: data.charts.trend.positive, borderColor: "#3bffb7", backgroundColor: "rgba(59,255,183,0.12)", tension: 0.35, fill: true },
                    { label: "Neutral", data: data.charts.trend.neutral, borderColor: "#ffd666", backgroundColor: "rgba(255,214,102,0.10)", tension: 0.35, fill: true },
                    { label: "Negative", data: data.charts.trend.negative, borderColor: "#ff6b6b", backgroundColor: "rgba(255,107,107,0.10)", tension: 0.35, fill: true }
                ]
            },
            options: commonOptions
        });
    }

    const sentimentEl = document.getElementById("sentimentChart");
    if (sentimentEl) {
        new Chart(sentimentEl, {
            type: "doughnut",
            data: {
                labels: data.charts.sentiment_distribution.labels,
                datasets: [{
                    data: data.charts.sentiment_distribution.values,
                    backgroundColor: ["rgba(59,255,183,0.75)", "rgba(255,214,102,0.75)", "rgba(255,107,107,0.75)"],
                    borderColor: "rgba(255,255,255,0.15)",
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: "right", labels: { color: "#b7c3e6" } } }
            }
        });
    }

    const sourceEl = document.getElementById("sourceChart");
    if (sourceEl) {
        new Chart(sourceEl, {
            type: "doughnut",
            data: {
                labels: data.charts.sources.labels,
                datasets: [{
                    data: data.charts.sources.values,
                    backgroundColor: ["#5ee7ff", "#7a7bff", "#3bffb7", "#ffd666", "#ff6b6b", "rgba(255,255,255,0.35)"]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: "right", labels: { color: "#b7c3e6" } } }
            }
        });
    }

    const topicsEl = document.getElementById("topicsChart");
    if (topicsEl) {
        new Chart(topicsEl, {
            type: "bar",
            data: {
                labels: data.charts.topics.labels,
                datasets: [{
                    label: "Mentions",
                    data: data.charts.topics.values,
                    backgroundColor: "rgba(94,231,255,0.35)",
                    borderColor: "rgba(94,231,255,0.85)",
                    borderWidth: 1,
                    borderRadius: 10
                }]
            },
            options: commonOptions
        });
    }
}

initDashboard();
