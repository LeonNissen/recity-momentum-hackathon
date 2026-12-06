export function validateCurve(curve, horizon) {
  const n = curve.actual.length;
  if ([curve.origin_utc,curve.target_utc,...Object.values(curve.models)].some(a=>a.length!==n)) throw Error('Forecast series lengths differ');
  for(let i=0;i<n;i++) {
    if(curve.target_utc[i]-curve.origin_utc[i]!==horizon*3600000) throw Error('Forecast origin and target are misaligned');
    if(i && curve.target_utc[i]<=curve.target_utc[i-1]) throw Error('Forecast timestamps are not ordered');
  }
  return curve;
}

export function windowIndices(times,start,end) {
  return times.map((t,i)=>t>=start&&t<=end?i:-1).filter(i=>i>=0);
}

export function forecastPath(times,values,indices,x,y,maxGap=21600000) {
  let previous=null,path='';
  for(const i of indices) {
    if(!Number.isFinite(values[i])) {previous=null;continue;}
    path+=`${previous===null||times[i]-previous>maxGap?'M':'L'}${x(times[i]).toFixed(2)},${y(values[i]).toFixed(2)} `;
    previous=times[i];
  }
  return path.trim();
}
