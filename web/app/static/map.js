const map = L.map("map");

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);

// start on opolskie voivodeship [south-west, north-east]
map.fitBounds([[49.97, 16.90], [51.20, 18.70]]);

// opolskie stations red, the rest blue
function stationStyle(feature) {
  const opolskie = feature.properties.voivodeship === "OPOLSKIE";
  return {
    radius: opolskie ? 8 : 6,
    color: opolskie ? "#c0392b" : "#2c6fbb",
    fillOpacity: 0.7,
  };
}

fetch("/api/stations")
  .then((res) => res.json())
  .then((data) => {
    L.geoJSON(data, {
      pointToLayer: (f, latlng) => L.circleMarker(latlng, stationStyle(f)),
      onEachFeature: (f, layer) => {
        const p = f.properties;
        layer.bindPopup(`<b>${p.name}</b><br>${p.county}, ${p.voivodeship.toLowerCase()}`);
      },
    }).addTo(map);
  });
