const fs=require('node:fs')
const assert=require('node:assert')
const file=process.argv[2]||'pitch.html'
const src=fs.readFileSync(file,'utf8').split('<script>')[1].split('</script>')[0]
if(file==='pitch.html') new Function(src)
else {
  const elements={}
  const document={querySelector:s=>elements[s]??={value:s==='#searchPlayer'?'':'0',scrollIntoView(){}}}
  const storage=new Map()
  const localStorage={getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)}
  new Function('document','assert','localStorage',src+`
    for(let i=0;i<pages.length;i++){
      openPage(i)
      assert(view.innerHTML.length>25,pages[i])
    }
    assert($('#duel').innerHTML.includes('minute'))
    assert($('#lineups').innerHTML.includes('field'))
    assert($('#agenda').innerHTML.length>0)
    if(people.length>=2){
      editFavorites()
      $('#favTeam').value=1
      $('#favPlayer').value=$('#watchPlayer').value=1
      $('#saveFav').onclick()
      assert($('#feedback').textContent.includes('diferiți'))
      $('#watchPlayer').value=2
      $('#saveFav').onclick()
      assert.deepStrictEqual(readPreferences(),pref)
      assert(pref.favorite!==pref.watch[0])
      assert(view.innerHTML.includes(esc(pref.names[pref.favorite])))
      editFavorites()
      assert.equal($('#favPlayer').value,1)
      assert.equal($('#watchPlayer').value,2)
      $('#clearFav').onclick()
      assert.deepStrictEqual(readPreferences(),{})
    }
    console.log(pages.length,'dashboard sections OK')
  `)(document,assert,localStorage)
}
