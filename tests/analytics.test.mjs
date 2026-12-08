import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
const code=readFileSync(new URL('../docs/analytics.js',import.meta.url),'utf8');const {summarize}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const rows=[[2025,1,'PB','230',10,2,4,12,0],[2025,2,'PB','101',30,3,8,20,0],[2024,1,'PB','230',20,1,5,10,0],[2025,1,'SP','116',100,10,20,50,0]];
test('recorte e razões usam denominadores do mesmo período',()=>{const v=summarize(rows,{year:2025,uf:'PB',start:1,end:2,min:1});assert.equal(v.current.incidents,40);assert.equal(v.rate,12.5);assert.equal(v.previous.incidents,20);assert.equal(v.ranking[0].road,'230');assert.deepEqual(v.trend.map(r=>r.incidents),[10,30])});
test('mínimo altera ranking sem alterar os totais',()=>{const v=summarize(rows,{year:2025,uf:'PB',start:1,end:2,min:20});assert.equal(v.current.incidents,40);assert.equal(v.ranking.length,1)});
test('recorte vazio e ano sem comparação não inventam taxas',()=>{const v=summarize(rows,{year:2023,uf:'PB',start:1,end:2,min:1});assert.equal(v.rate,null);assert.equal(v.previous,null);assert.equal(v.ranking.length,0)});
