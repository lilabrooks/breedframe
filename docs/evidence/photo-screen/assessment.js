async page => {
    const records = RECORDS;
    const pageErrors = [];
    const onError = error => pageErrors.push(String(error));
    page.on('pageerror', onError);
    let shown=0, rejected=0, uncertain=0;
    try {
        for (const [n, id, wanted, title] of records) {
            const response = await page.goto('http://127.0.0.1:18771/?check='+n+'#'+id, {waitUntil:'domcontentloaded'});
            if (!response.ok()) throw Error('page '+n+' status '+response.status());
            const panel = page.getByRole('region', {name: '03 Assessment'});
            const heading = panel.getByRole('heading',{level:3});
            await heading.waitFor({timeout:5000});
            const actual = await heading.textContent();
            const list = panel.getByRole('list',{name:'Possible visual matches in model order'});
            const labels = await list.getByRole('listitem').allTextContents();
            const forbidden = await page.getByText(/Yes, I see one clear dog|See model guesses|Top visual match:/).filter({visible:true}).count();
            const scores = await panel.getByText('See breed rankings and model scores',{exact:true}).filter({visible:true}).count();
            const direct = await panel.getByText('Direct classifier guesses',{exact:true}).filter({visible:true}).count();
            const href = await page.getByRole('link',{name:/Download assessment/}).getAttribute('href');
            const expected = Number(wanted.length>0);
            if (actual!==title || JSON.stringify(wanted)!==JSON.stringify(labels) || forbidden || scores!==expected || direct!==expected || href!=='/api/cases/'+id+'/report')
                throw Error(JSON.stringify({n,actual,labels,wanted,forbidden,direct,scores,href}));
            if(wanted.length) shown++;
            else if(title==='Photo not suitable') rejected++;
            else uncertain++;
        }
    } finally {page.off('pageerror',onError)}
    if(pageErrors.length)throw Error(JSON.stringify(pageErrors));
    return {first:records[0][0],last:records.at(-1)[0],shown,rejected,uncertain,pageErrors};
}
