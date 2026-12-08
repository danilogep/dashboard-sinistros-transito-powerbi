export const months=['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'];
export function summarize(records,{year,uf='BRASIL',start=1,end=10,min=100,order='rate'}){
 const select=y=>records.filter(r=>r[0]===y&&(uf==='BRASIL'||r[2]===uf)&&r[1]>=start&&r[1]<=end);
 const sum=rows=>rows.reduce((s,r)=>({incidents:s.incidents+r[4],deaths:s.deaths+r[5],injured:s.injured+r[6],vehicles:s.vehicles+r[7]}),{incidents:0,deaths:0,injured:0,vehicles:0});
 const rows=select(year),current=sum(rows),previousRows=select(year-1),previous=previousRows.length?sum(previousRows):null;
 const roads=new Map();for(const r of rows){const key=r[2]+'|'+r[3],v=roads.get(key)||{uf:r[2],road:r[3],incidents:0,deaths:0};v.incidents+=r[4];v.deaths+=r[5];roads.set(key,v)}
 const ranking=[...roads.values()].filter(r=>r.incidents>=min&&r.road!=='Não informada').map(r=>({...r,rate:r.deaths/r.incidents*100})).sort((a,b)=>b[order]-a[order]||b.incidents-a.incidents||a.road.localeCompare(b.road));
 const trend=Array.from({length:end-start+1},(_,i)=>{const m=start+i;return {month:m,label:months[m-1],...sum(rows.filter(r=>r[1]===m))}});
 return {current,previous,rate:current.incidents?current.deaths/current.incidents*100:null,ranking,trend,rows};
}
