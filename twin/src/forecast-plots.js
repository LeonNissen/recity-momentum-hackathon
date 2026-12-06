import {forecastPath,validateCurve,windowIndices} from './forecast-series.js';

const DAY=86400000;
const labels={chronos2_finetuned:'Fine-tuned Chronos-2 · 120M',chronos2_zero_shot:'Pretrained Chronos-2',chronos3_zero_shot:'Pretrained Chronos-3 · 473M',chronos3_large_zero_shot:'Pretrained Chronos-3 · 1.5B',lightgbm_refit:'Refit LightGBM',gauge_weather:'LightGBM + past weather',gauge_only:'LightGBM · gauge only',lightgbm:'LightGBM',surge_persistence:'Surge persistence',tide_only:'Tide only',persistence:'Last observed value',seasonal_day:'Daily seasonal baseline',seasonal_week:'Weekly seasonal baseline'};
const palette={chronos2_finetuned:'#75e4bc',chronos2_zero_shot:'#62bdff',chronos3_zero_shot:'#fb9ab7',chronos3_large_zero_shot:'#c6a0ff',lightgbm_refit:'#ffc477',gauge_weather:'#75e4bc',gauge_only:'#ffc477',lightgbm:'#75e4bc',surge_persistence:'#62bdff',tide_only:'#b5adb0',persistence:'#fb9ab7',seasonal_day:'#ffc477',seasonal_week:'#c6a0ff'};
const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
const utc=(t)=>new Date(t).toISOString().slice(0,16).replace('T',' ')+' UTC';
const date=(t)=>new Date(t).toISOString().slice(0,10);
function selectControl(title,options){const label=node('label',title),select=node('select');for(const [value,text]of options){const option=node('option',text);option.value=value;select.append(option);}label.append(select);return {label,select};}

function drawPlot(host,times,indices,series,unit,error=false){
  host.replaceChildren();
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
  const W=1000,H=error?210:330,margin={left:72,right:22,top:28,bottom:45};
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);svg.classList.add('forecast-svg');svg.setAttribute('role','img');svg.setAttribute('aria-label',error?`Forecast errors in ${unit}`:`Observed and forecast values in ${unit}`);
  host.append(svg);
  if(!indices.length)return null;
  const values=series.flatMap(s=>indices.map(i=>s.values[i])).filter(Number.isFinite);
  if(error)values.push(0);
  if(!values.length)return null;
  let low=Math.min(...values),high=Math.max(...values);const padding=Math.max((high-low)*.08,.01);low-=padding;high+=padding;
  const start=times[indices[0]],end=Math.max(start+1,times[indices.at(-1)]);
  const x=t=>margin.left+(t-start)/(end-start)*(W-margin.left-margin.right);
  const y=v=>H-margin.bottom-(v-low)/(high-low)*(H-margin.top-margin.bottom);
  function shape(tag,attrs,text){const element=document.createElementNS(ns,tag);for(const [k,v]of Object.entries(attrs))element.setAttribute(k,v);if(text!=null)element.textContent=text;svg.append(element);return element;}
  for(let i=0;i<5;i++){const value=low+(high-low)*i/4,yy=y(value);shape('line',{x1:margin.left,x2:W-margin.right,y1:yy,y2:yy,stroke:'#2e3b42'});shape('text',{x:margin.left-10,y:yy+4,'text-anchor':'end',fill:'#c2d0d7','font-size':13},value.toFixed(Math.abs(high-low)<10?2:0));}
  for(let i=0;i<5;i++){const time=start+(end-start)*i/4;shape('text',{x:x(time),y:H-18,'text-anchor':i===0?'start':i===4?'end':'middle',fill:'#c2d0d7','font-size':12},utc(time).replace(' UTC',''));}
  shape('text',{x:margin.left,y:17,fill:'#d8e7eb','font-size':13},`${error?'Prediction − measurement':'Value'} · ${unit}`);
  if(error)shape('line',{x1:margin.left,x2:W-margin.right,y1:y(0),y2:y(0),stroke:'#e6eef2','stroke-dasharray':'5 5','stroke-opacity':.7});
  for(const s of series)shape('path',{d:forecastPath(times,s.values,indices,x,y),fill:'none',stroke:s.color,'stroke-width':s.id==='actual'?2.5:1.8,'stroke-opacity':s.id==='actual'?1:.85,'stroke-linejoin':'round'});
  const cursor=shape('line',{x1:margin.left,x2:margin.left,y1:margin.top,y2:H-margin.bottom,stroke:'#f0f5f7','stroke-opacity':.5});
  return {svg,cursor,x,fromClient(clientX){const rect=svg.getBoundingClientRect();return start+((clientX-rect.left)/rect.width*W-margin.left)/(W-margin.left-margin.right)*(end-start);}};
}

export function mountForecastPlots(parent,all,kind){
  if(!all?.datasets?.length)return;
  const host=node('section',null,'forecast-section');parent.append(host);
  host.append(node('h3','Measured values and genuine held-out forecasts'));
  const controls=node('div',null,'filter-row');host.append(controls);
  const cohort=selectControl('Experiment',all.datasets.map(d=>[d.id,d.label]));cohort.select.id=`${kind}-forecast-cohort`;cohort.select.value=all.datasets.at(-1).id;
  const study=selectControl('Target',kind==='water'?[['water','Seattle water level']]:[['load_mw','BPA electricity load'],['solar_mw','BPA solar generation']]);study.select.id=`${kind}-forecast-study`;
  const horizon=selectControl('Forecast ahead',[['1','1 hour'],['6','6 hours'],['24','24 hours']]);horizon.select.value='6';horizon.select.id=`${kind}-forecast-horizon`;
  const duration=selectControl('Visible span',[['2','2 days'],['7','7 days'],['30','30 days'],['all','Full test period']]);duration.select.value='7';duration.select.id=`${kind}-forecast-span`;
  const startLabel=node('label','Target dates · UTC'),startInput=node('input');startInput.type='date';startInput.id=`${kind}-forecast-date`;startLabel.append(startInput);
  controls.append(cohort.label,study.label,horizon.label,duration.label,startLabel);
  const buttons=node('div',null,'forecast-actions'),previous=node('button','Earlier'),next=node('button','Later'),peak=node('button','Peak measured week');buttons.append(previous,next,peak);host.append(buttons);
  const note=node('p',null,'source'),legend=node('div',null,'forecast-legend'),windowInfo=node('p'),plotHost=node('div',null,'forecast-scroll'),errorHost=node('div',null,'forecast-scroll'),tooltip=node('p','Hover a line to inspect its real forecast origin, target and values','forecast-tooltip'),scores=node('div',null,'forecast-full-scores');
  tooltip.setAttribute('aria-live','polite');host.append(note,legend,windowInfo,plotHost,errorHost,tooltip,scores);
  let curve,selected=new Set(),keys=[],active=0,chart,errorChart,visible=[],dataset,currentStudy;
  function inspect(index){
    if(index==null)return;
    active=index;const unit=currentStudy==='water'?'m MSL':'MW',errorUnit=currentStudy==='water'?'cm':'MW',factor=currentStudy==='water'?100:1;
    const parts=[`Measured ${curve.actual[index].toFixed(3)} ${unit}`];
    for(const key of keys.filter(k=>selected.has(k))){const p=curve.models[key][index];parts.push(`${labels[key]||key}: ${p.toFixed(3)} (${((p-curve.actual[index])*factor).toFixed(2)} ${errorUnit} error)`);}
    tooltip.textContent=`Target ${utc(curve.target_utc[index])} · forecast origin ${utc(curve.origin_utc[index])} · ${parts.join(' · ')}`;
    for(const c of [chart,errorChart])if(c){c.cursor.setAttribute('x1',c.x(curve.target_utc[index]));c.cursor.setAttribute('x2',c.x(curve.target_utc[index]));}
  }
  function render(){
    const first=curve.target_utc[0],last=curve.target_utc.at(-1),days=duration.select.value;
    const requested=Date.parse(startInput.value+'T00:00:00Z');
    const start=days==='all'?first:Math.max(first,Math.min(Number.isFinite(requested)?requested:first,last));
    if(days!=='all')startInput.value=date(start);
    const end=days==='all'?last:start+Number(days)*DAY;
    visible=windowIndices(curve.target_utc,start,end);
    previous.disabled=days==='all'||start<=first;next.disabled=days==='all'||end>=last;startInput.disabled=days==='all';
    const series=[{id:'actual',color:'#f3f6f7',values:curve.actual},...keys.filter(k=>selected.has(k)).map(k=>({id:k,color:palette[k]||'#9adce9',values:curve.models[k]}))];
    const unit=currentStudy==='water'?'m relative to MSL':'MW',errorUnit=currentStudy==='water'?'cm':'MW',factor=currentStudy==='water'?100:1;
    chart=drawPlot(plotHost,curve.target_utc,visible,series,unit);
    errorChart=drawPlot(errorHost,curve.target_utc,visible,series.filter(s=>s.id!=='actual').map(s=>({...s,values:s.values.map((v,i)=>(v-curve.actual[i])*factor)})),errorUnit,true);
    windowInfo.textContent=visible.length?`${visible.length} plotted observations · ${utc(curve.target_utc[visible[0]])} to ${utc(curve.target_utc[visible.at(-1)])} · ${curve.actual.length.toLocaleString()} observations in the full selected test cohort`:'No observations in this date window';
    for(const c of [chart,errorChart])if(c){c.svg.tabIndex=0;c.svg.onpointermove=e=>{const time=c.fromClient(e.clientX);const nearest=visible.reduce((best,i)=>Math.abs(curve.target_utc[i]-time)<Math.abs(curve.target_utc[best]-time)?i:best,visible[0]);inspect(nearest);};c.svg.onkeydown=e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();const position=visible.indexOf(active),offset=e.key==='ArrowLeft'?-1:1;inspect(visible[Math.max(0,Math.min(visible.length-1,position+offset))]);}};}
    if(visible.length)inspect(visible[0]);else tooltip.textContent='No observations in this date window';
  }
  function load(){
    dataset=all.datasets.find(d=>d.id===cohort.select.value);currentStudy=study.select.value;
    curve=validateCurve(dataset.studies[currentStudy].horizons[horizon.select.value],Number(horizon.select.value));keys=Object.keys(curve.models);
    selected=new Set(keys.filter(k=>['chronos2_finetuned','chronos3_large_zero_shot','lightgbm_refit','gauge_weather','gauge_only','lightgbm','surge_persistence','seasonal_day'].includes(k)));
    startInput.min=date(curve.target_utc[0]);startInput.max=date(curve.target_utc.at(-1));if(!startInput.value||startInput.value<startInput.min||startInput.value>startInput.max)startInput.value=startInput.min;
    note.textContent=`${dataset.note} White is measured; coloured lines are saved predictions. Every predicted point was issued ${horizon.select.value} hours before its target timestamp. Lines connect available observations without smoothing; long missing-data gaps are left open. Error plot below uses the same rows.`;
    legend.replaceChildren();const observed=node('span','● Measured');observed.style.color='#f3f6f7';legend.append(observed);
    for(const key of keys){const label=node('label'),box=node('input');box.type='checkbox';box.checked=selected.has(key);box.setAttribute('aria-label',labels[key]||key);label.style.color=palette[key]||'#9adce9';label.append(box,document.createTextNode(labels[key]||key));box.onchange=()=>{if(box.checked)selected.add(key);else selected.delete(key);render();};legend.append(label);}
    scores.replaceChildren(node('h4','MAE across the full selected test cohort'));
    for(const key of keys){const mae=curve.models[key].reduce((sum,p,i)=>sum+Math.abs(p-curve.actual[i]),0)/curve.actual.length;const factor=currentStudy==='water'?100:1;const row=node('p',`${labels[key]||key}: ${(mae*factor).toFixed(2)} ${currentStudy==='water'?'cm':'MW'} · ${curve.actual.length.toLocaleString()} forecasts`);row.style.color=palette[key]||'#9adce9';scores.append(row);}
    render();
  }
  for(const select of [cohort.select,study.select,horizon.select])select.onchange=load;
  duration.select.onchange=render;startInput.onchange=render;
  previous.onclick=next.onclick=(e)=>{const move=e.currentTarget===previous?-1:1;startInput.value=date(Date.parse(startInput.value+'T00:00:00Z')+move*Number(duration.select.value)*DAY);render();};
  peak.onclick=()=>{const index=curve.actual.reduce((best,v,i)=>v>curve.actual[best]?i:best,0);duration.select.value='7';startInput.value=date(Math.max(curve.target_utc[0],curve.target_utc[index]-3*DAY));render();};
  load();
}
