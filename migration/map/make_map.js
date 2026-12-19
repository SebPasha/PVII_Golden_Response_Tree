// Writes world_map.json for the Regional messages map: land and each project country as SVG paths, projected
// once here (Equal Earth, centred on 30°E so the Pacific islands and all of the Americas sit inside the frame),
// and a point for every project country, small islands included.
//   cd migration/map && npm install d3-geo@3.1.1 topojson-client@3.1.0 world-atlas@2.0.2 && node make_map.js
const fs = require("fs"), d3 = require("d3-geo"), topo = require("topojson-client");
const W = 1000, H = 470;
const atlas = require("world-atlas/countries-110m.json");
const PTS = {  // [lat, lon] near each country's middle (the capital for island states)
  afghanistan: [33.9, 67.7], bangladesh: [23.7, 90.4], bhutan: [27.5, 90.4], brazil: [-10, -52], brunei: [4.5, 114.7],
  cambodia: [12.6, 104.9], china: [35.9, 104.2], colombia: [4.6, -74.3], cook_islands: [-21.2, -159.8], egypt: [26.8, 30.8],
  estonia: [58.6, 25.0], ethiopia: [9.1, 40.5], fiji: [-17.7, 178.1], ghana: [7.9, -1.0], india: [21.5, 79.0],
  indonesia: [-2.5, 117.5], iran: [32.4, 53.7], jamaica: [18.1, -77.3], japan: [36.2, 138.3], kazakhstan: [48.0, 66.9],
  kenya: [0.2, 37.9], kiribati: [1.4, 173.0], laos: [19.9, 102.5], malaysia: [4.2, 101.98], maldives: [3.2, 73.2],
  marshall_islands: [7.1, 171.2], mongolia: [46.9, 103.8], morocco: [31.8, -7.1], myanmar: [21.9, 95.96], nauru: [-0.52, 166.9],
  nepal: [28.4, 84.1], nigeria: [9.1, 8.7], pakistan: [30.4, 69.3], palau: [7.5, 134.6], papua_new_guinea: [-6.3, 143.96],
  peru: [-9.2, -75.0], philippines: [12.9, 121.8], poland: [51.9, 19.1], rwanda: [-1.9, 29.9], samoa: [-13.8, -172.1],
  saudi_arabia: [23.9, 45.1], serbia: [44.0, 21.0], solomon_islands: [-9.6, 160.2], south_korea: [36.3, 127.8],
  sri_lanka: [7.9, 80.8], taiwan: [23.7, 121.0], thailand: [15.9, 100.99], timor_leste: [-8.9, 125.7], tonga: [-21.2, -175.2],
  tuvalu: [-7.1, 177.6], uae: [23.4, 53.8], uruguay: [-32.5, -55.8], uzbekistan: [41.4, 64.6], vanuatu: [-15.4, 166.96],
  vietnam: [14.1, 108.3],
  usa: [39.8, -98.6], canada: [56.1, -106.3], united_kingdom: [54.0, -2.0], germany: [51.2, 10.4], france: [46.6, 2.2],
  italy: [42.8, 12.6], australia: [-25.3, 133.8], chile: [-35.7, -71.5], mexico: [23.6, -102.6], bolivia: [-16.3, -63.6],
  south_africa: [-30.6, 22.9], turkiye: [39.0, 35.2], moldova: [47.4, 28.4], tajikistan: [38.9, 71.3],
  micronesia: [6.9, 158.2],
};
const NAME = { "Solomon Is.": "solomon_islands", "Vietnam": "vietnam", "United Arab Emirates": "uae", "Marshall Is.": "marshall_islands",
  "Cook Is.": "cook_islands", "United States of America": "usa", "Turkey": "turkiye", "Micronesia": "micronesia" };
const slugOf = n => NAME[n] || n.toLowerCase().replace(/[^a-z]+/g, "_");
const proj = d3.geoEqualEarth().rotate([-30, 0]).fitExtent([[4, 4], [W - 4, H - 4]], { type: "Sphere" });
const path = d3.geoPath(proj).digits(1);
const all = topo.feature(atlas, atlas.objects.countries).features.filter(f => f.properties.name !== "Antarctica");
const out = { w: W, h: H, sphere: path({ type: "Sphere" }), land: "", countries: {}, pts: {} };
const others = [];
for (const f of all) {
  const s = slugOf(f.properties.name);
  if (PTS[s]) out.countries[s] = path(f); else others.push(f);
}
out.land = path({ type: "FeatureCollection", features: others });
for (const [s, [la, lo]] of Object.entries(PTS)) out.pts[s] = proj([lo, la]).map(v => Math.round(v * 10) / 10);
fs.writeFileSync(__dirname + "/../world_map.json", JSON.stringify(out));
console.log("world_map.json:", Object.keys(out.countries).length, "country shapes,", Object.keys(out.pts).length, "points,",
  Math.round(JSON.stringify(out).length / 1024), "KB");
