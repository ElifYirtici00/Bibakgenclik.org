"use strict";

const mapElement = document.getElementById("map");
const people = JSON.parse(document.getElementById("map-people").textContent);
const activeRequests = new Set(JSON.parse(document.getElementById("active-visit-requests").textContent));
const peopleById = new Map(people.map(person => [person.id, person]));
const map = L.map(mapElement, { maxZoom: 14, minZoom: 10 }).setView([40.73, 30.39], 12);
const cluster = L.markerClusterGroup();
const sidebar = document.getElementById("sidebar");
const sidebarBackdrop = document.getElementById("sidebarBackdrop");
const sidebarToggle = document.getElementById("mobileSidebarToggle");
const list = document.getElementById("yasli-listesi");

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);

function isMobile() {
    return window.innerWidth <= 900;
}

function setSidebarOpen(isOpen) {
    isOpen = isMobile() && isOpen;
    sidebar.classList.toggle("is-open", isOpen);
    document.body.classList.toggle("sidebar-open", isOpen);
    sidebarToggle.setAttribute("aria-expanded", String(isOpen));
    sidebarToggle.querySelector("span").textContent = isOpen ? "Haritaya Dön" : "Listeyi Aç";
}

function toggleSidebar() {
    setSidebarOpen(!sidebar.classList.contains("is-open"));
}

sidebarToggle.addEventListener("click", toggleSidebar);
document.getElementById("sidebarHandle").addEventListener("click", toggleSidebar);
sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
window.addEventListener("resize", () => {
    setSidebarOpen(sidebar.classList.contains("is-open"));
    map.invalidateSize();
});

function visitUrl(base, id) {
    return base.replace(/\/0\/$/, `/${id}/`);
}

function renderPopup(person) {
    const popup = document.getElementById("visit-popup").content.firstElementChild.cloneNode(true);
    popup.querySelector(".popup-title").textContent = person.ad_soyad;
    const badge = popup.querySelector(".badge");
    badge.classList.add(person.badge);
    badge.textContent = person.message;
    popup.querySelector(".visit-date").textContent = person.son_ziyaret_tarihi;
    popup.querySelector(".popup-need-box span").textContent = person.ihtiyac;

    const actions = popup.querySelector(".popup-action-area");
    if (activeRequests.has(person.id)) {
        const status = document.createElement("div");
        status.className = "popup-request-pending";
        status.textContent = "⏳ Ziyaret İsteği Gönderildi";
        const link = document.createElement("a");
        link.href = visitUrl(mapElement.dataset.completeUrl, person.id);
        link.className = "btn-mark-visited popup-complete-visit";
        link.textContent = "✅ Ziyareti Tamamla";
        actions.append(status, link);
    } else if (mapElement.dataset.volunteer === "true" && person.color !== "green") {
        const form = document.getElementById("visit-request").content.firstElementChild.cloneNode(true);
        form.setAttribute("action", visitUrl(form.getAttribute("action"), person.id));
        actions.append(form);
    } else if (person.color === "green") {
        const status = document.createElement("div");
        status.className = "popup-visited-state";
        status.textContent = "✨ Ziyaret Edildi";
        actions.append(status);
    }
    return popup;
}

function focusOnPerson(person) {
    if (person.enlem === null || person.boylam === null) {
        return;
    }
    const location = [person.enlem, person.boylam];
    const zoom = 14;
    const point = map.project(location, zoom);
    const sidebarOffset = isMobile() ? 0 : Math.max(sidebar.offsetWidth / 2 - 110, 70);
    const popupOffset = Math.max(map.getSize().y * 0.22, 140);
    const center = map.unproject(point.subtract(L.point(sidebarOffset, popupOffset)), zoom);

    setSidebarOpen(false);
    map.flyTo(center, zoom, { animate: true, duration: 1.5 });
    L.popup({ className: "custom-popup-wrapper", autoPan: false, offset: L.point(0, -8) })
        .setLatLng(location)
        .setContent(renderPopup(person))
        .openOn(map);
}

for (const person of people) {
    if (person.enlem === null || person.boylam === null) {
        continue;
    }
    const icon = L.divIcon({ className: `person-marker ${person.renk}`, iconSize: [20, 20] });
    const marker = L.marker([person.enlem, person.boylam], { icon });
    marker.on("click", () => focusOnPerson(person));
    cluster.addLayer(marker);
}
map.addLayer(cluster);

function createCard(person) {
    const card = document.createElement("div");
    card.classList.add("person-card", person.renk);
    card.dataset.personId = person.id;

    const header = document.createElement("div");
    header.className = "card-header";
    const name = document.createElement("strong");
    name.textContent = person.ad_soyad;
    const badge = document.createElement("span");
    badge.classList.add("badge", person.badge);
    badge.textContent = person.message;
    header.append(name, badge);

    const details = document.createElement("div");
    details.className = "card-body-text";
    const need = document.createElement("p");
    need.textContent = `📦 İhtiyaç: ${person.ihtiyac}`;
    const lastVisit = document.createElement("p");
    lastVisit.textContent = `🗓️ Son: ${person.son_ziyaret_tarihi}`;
    details.append(need, lastVisit);
    card.append(header, details);
    return card;
}

list.addEventListener("click", event => {
    const card = event.target.closest("[data-person-id]");
    if (card && peopleById.has(Number(card.dataset.personId))) {
        focusOnPerson(peopleById.get(Number(card.dataset.personId)));
    }
});

let pendingSearch;
let searchTimer;
document.getElementById("searchInput").addEventListener("input", event => {
    clearTimeout(searchTimer);
    pendingSearch?.abort();
    const query = event.target.value;
    searchTimer = setTimeout(async () => {
        pendingSearch = new AbortController();
        const { signal } = pendingSearch;
        const url = new URL(mapElement.dataset.searchUrl, window.location.origin);
        url.searchParams.set("q", query);
        try {
            const response = await fetch(url, { signal });
            if (!response.ok || response.redirected) {
                return;
            }
            const { results } = await response.json();
            if (signal.aborted) {
                return;
            }
            for (const person of results) {
                peopleById.set(person.id, person);
            }
            list.replaceChildren(...results.map(createCard));
        } catch (error) {
            if (error.name !== "AbortError") {
                console.warn("Harita araması tamamlanamadı.");
            }
        }
    }, 150);
});

document.querySelectorAll(".success-toast").forEach((toast, index) => {
    setTimeout(() => toast.classList.add("is-visible"), 150 + index * 120);
    setTimeout(() => toast.classList.remove("is-visible"), 3500 + index * 120);
    setTimeout(() => toast.remove(), 4100 + index * 120);
});
