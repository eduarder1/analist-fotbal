const fs=require('node:fs')
const assert=require('node:assert')
const file=process.argv[2]||'pitch.html'
const src=fs.readFileSync(file,'utf8').split('<script>')[1].split('</script>')[0]
if(file==='pitch.html') new Function(src)
else {
  const elements={}
  const document={querySelector:s=>elements[s]??={value:s==='#searchPlayer'?'':'0',scrollIntoView(){}}}
  new Function('document','assert',src+`
    for(let i=0;i<pages.length;i++){
      openPage(i)
      assert(view.innerHTML.length>25,pages[i])
    }
    assert($('#duel').innerHTML.includes('minute'))
    assert($('#lineups').innerHTML.includes('field'))
    assert($('#agenda').innerHTML.length>0)
    console.log(pages.length,'dashboard sections OK')
  `)(document,assert)
}
