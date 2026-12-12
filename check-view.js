const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const fields={db:{value:'20'},rho:{value:'0.95'},width:{value:'8'}}
const document={getElementById(k){return fields[k]??={}}}
vm.runInNewContext(fs.readFileSync('MIMO-FixedPoint.html','utf8').split('<script>')[1].split('</script>')[0],{document})
assert.match(fields.rows.innerHTML,/4.7501%/)
assert.match(fields.hw.innerHTML,/1062/)
assert.match(fields.hold.textContent,/0.8987%/)
assert.match(fields.rx.innerHTML,/2119/)
for(const db of [0,5,10,15,20,25])for(const rho of ['0.0','0.95'])for(let i=0;i<9;i++)for(const w of [6,8,10,12]){
 fields.db.value=String(db);fields.rho.value=rho;fields.which.value=i;fields.width.value=String(w)
 document.onchange()
 assert.equal(fields.rows.innerHTML.split('<tr>').length,11)
 assert.equal(fields.cells.innerHTML.split('<div').length,17)
 assert.equal(fields.cells.innerHTML.split('winner').length,2)
 assert.equal(fields.hw.innerHTML.split('<tr>').length,3)
}
console.log('432 view combinations passed')
