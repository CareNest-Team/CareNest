const statusBox = document.getElementById("locationStatus");
const startButton = document.getElementById("startSharing");
const stopButton = document.getElementById("stopSharing");
const locationsBox = document.getElementById("familyLocations");

let map = null;
let markers = [];

function setStatus(message) {
  if (statusBox) statusBox.textContent = message;
}

async function sendPosition(position) {
  const response = await fetch("/api/location/share", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      latitude: position.coords.latitude,
      longitude: position.coords.longitude,
      accuracy: position.coords.accuracy
    })
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.message || "Could not save location.");
  setStatus("Your location is being shared with your family.");
}

function startSharing() {
  if (!navigator.geolocation) {
    setStatus("This browser does not support location services.");
    return;
  }
  setStatus("Requesting your location permission…");
  navigator.geolocation.getCurrentPosition(
    async position => {
      try {
        await sendPosition(position);
        loadFamilyLocations();
      } catch (error) {
        setStatus(error.message);
      }
    },
    error => {
      const messages = {
        1: "Location permission was denied. Allow it in your browser settings if you want to share.",
        2: "Your location is currently unavailable.",
        3: "Location request timed out. Please try again."
      };
      setStatus(messages[error.code] || "Unable to get your location.");
    },
    {enableHighAccuracy: true, timeout: 15000, maximumAge: 10000}
  );
}

async function stopSharing() {
  try {
    const response = await fetch("/api/location/stop", {method: "POST"});
    const data = await response.json();
    setStatus(data.message || "Location sharing stopped.");
  } catch {
    setStatus("Could not stop sharing. Please try again.");
  }
}

function setupMap() {
  if (!window.L || map) return;
  map = L.map("map").setView([12.9716, 77.5946], 11);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(map);
}

async function loadFamilyLocations() {
  if (!locationsBox) return;
  try {
    const response = await fetch("/api/location/members");
    const data = await response.json();
    if (!response.ok) throw new Error("Could not load family locations.");
    locationsBox.innerHTML = "";
    markers.forEach(marker => marker.remove());
    markers = [];
    setupMap();

    if (!data.members.length) {
      locationsBox.textContent = "No other family members are sharing their location right now.";
      return;
    }

    data.members.forEach(member => {
      const item = document.createElement("div");
      item.className = "location-item";
      item.textContent = `${member.name} — location shared`;
      locationsBox.appendChild(item);

      if (member.latitude !== null && member.longitude !== null && map) {
        const marker = L.marker([Number(member.latitude), Number(member.longitude)])
          .addTo(map).bindPopup(member.name);
        markers.push(marker);
      }
    });
    if (markers.length) {
      const group = L.featureGroup(markers);
      map.fitBounds(group.getBounds().pad(0.2));
    }
  } catch (error) {
    locationsBox.textContent = error.message;
  }
}

if (startButton) startButton.addEventListener("click", startSharing);
if (stopButton) stopButton.addEventListener("click", stopSharing);
loadFamilyLocations();
