// Replaces the server-backed entry only in the judge/static build.
import './autocity.css';
const $ = (query) => document.querySelector(query);
$('#search').innerHTML = '<h3>Saved cities</h3><p>This edition opens saved evidence and models. Creating a new city needs the local Autocity service.</p><p><a href="./explorer.html">Explore the city data →</a></p><p><a href="./future.html?path=seattle-pitch-2080">Play the Seattle 2080 pitch →</a></p>';
$('#map').innerHTML = '<div style="padding:40px"><h2>Seattle 2080</h2><p>Open the streamed model or inspect the worst-case source maps in the explorer.</p><a href="./future.html">Open the model →</a></div>';
$('#generator-nav').hidden = true;
$('#log').hidden = true;
document.body.classList.add('static'); // no search here: the saved-city panel stands in the map's place (#i180)
$('#known').insertAdjacentHTML('afterbegin', '<h3>Included cities</h3>');
try {
  const response = await fetch('/data/cities.json');
  if (!response.ok) throw Error(`Saved city catalog: HTTP ${response.status}`);
  const catalog = await response.json();
  for (const city of catalog.cities) {
    const item = document.createElement('li'), link = document.createElement('a');
    link.href = './explorer.html?city=' + encodeURIComponent(city.id);
    link.textContent = city.name;
    item.append(link); $('#known ul').append(item);
  }
} catch (error) { $('#known ul').textContent = error.message; }
