import base64, json, os, subprocess, sys, tempfile, unittest
S=os.environ.get('MD') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'../scripts/mail_dns.py')
def der(bits):
    n=(1<<(bits-1))|1; b=n.to_bytes((bits+7)//8,'big'); b=b'\0'+b if b[0]&128 else b
    def L(x): return bytes([x]) if x<128 else bytes([0x80|((x.bit_length()+7)//8)])+x.to_bytes((x.bit_length()+7)//8,'big')
    T=lambda t,v: bytes([t])+L(len(v))+v
    k=T(0x30,T(2,b)+T(2,b'\1\0\1')); return base64.b64encode(T(0x30,T(0x30,bytes.fromhex('06092a864886f70d0101010500'))+T(3,b'\0'+k))).decode()
def run(dom,rec,*a,mail=None):
    with tempfile.TemporaryDirectory() as d:
        f=os.path.join(d,'r.json'); 
        with open(f,'w') as h: json.dump(rec,h)
        x=[sys.executable,'-I',S,dom,'--records',f,'--json',*a]
        if mail is not None: 
            m=os.path.join(d,'m.txt')
            with open(m,'w') as h: h.write(mail)
            x+=['--headers',m]
        p=subprocess.run(x,capture_output=True,text=True); return p.returncode,(json.loads(p.stdout) if p.stdout.startswith('{') else p.stdout),p.stderr
G={'MX a.example':['10 mx.a.example.'],'TXT a.example':['hello','v=spf1 include:s.example -all'],'TXT s.example':['v=spf1 ip4:192.0.2.1 -all'],'TXT _dmarc.a.example':['v=DMARC1; p=reject; rua=mailto:r@a.example'],'TXT k._domainkey.a.example':['v=DKIM1; k=rsa; p='+der(2048)]}
class T(unittest.TestCase):
    def j(s,r,k): return ' | '.join(r[1][k])
    def test_review3(s):
        for spf in ('v=spf1 redirect=x..y -all','v=spf1 redirect= -all','v=spf1 foo=100% -all'):
            r=run('a.example',{**G,'TXT a.example':[spf]}); s.assertEqual(r[0],1,(spf,r))
        for spf in ('v=spf1 redirect=s.example -all','v=spf1 foo=%{d} -all','v=spf1 redirect=%{d}.s.example'):
            s.assertEqual(run('a.example',{**G,'TXT a.example':[spf]})[0],0,spf)
        for rua,word in (('oops','does not count'),('mailto:r@a.example','counts as p=none')):
            r=run('a.example',{**G,'TXT _dmarc.a.example':['v=DMARC1; p=foo; rua='+rua]}); s.assertEqual(r[0],1); s.assertIn(word,s.j(r,'problems'))
        r=run('a.example',G,mail='\ufeffFrom: x@a.example\nAuthentication-Results: mx.b.example; dkim=pass header.d=a.example\n\nhi\n')
        s.assertEqual(r[1]['facts']['mail']['from'],'a.example'); s.assertEqual(r[0],0,r)
    def test_good(s):
        r=run('a.example',G,'--selector','k'); s.assertEqual(r[0],0,r); s.assertEqual(r[1]['facts']['dkim'],[{'selector':'k','type':'rsa','bits':2048}]); s.assertEqual(r[1]['facts']['spf_count'][0]['lookups'],1)
    def test_two_spf(s):
        r=run('a.example',{**G,'TXT a.example':['v=spf1 -all','v=spf1 include:s.example ~all']}); s.assertEqual(r[0],1); s.assertIn('2 records',s.j(r,'problems')); s.assertEqual([x['lookups'] for x in r[1]['facts']['spf_count']],[0,1])
    def test_eleven(s):
        g={**G,'TXT a.example':['v=spf1 '+' '.join(f'include:v{i}.example' for i in range(5))+' a mx -all']}
        for i in range(5): g[f'TXT v{i}.example']=['v=spf1 include:s.example -all'] if i<4 else ['v=spf1 -all']
        g['A a.example']=['192.0.2.9']; r=run('a.example',g); s.assertEqual(r[1]['facts']['spf_count'][0]['lookups'],11); s.assertEqual(r[0],1)
    def test_ten_ok(s):
        g={**G,'TXT a.example':['v=spf1 '+' '.join(f'include:v{i}.example' for i in range(10))+' -all']}
        for i in range(10): g[f'TXT v{i}.example']=['v=spf1 -all']
        r=run('a.example',g); s.assertEqual(r[0],0,r); s.assertIn('10 of 10',s.j(r,'weak'))
    def test_redirect_loop_void(s):
        r=run('a.example',{**G,'TXT a.example':['v=spf1 redirect=b.example'],'TXT b.example':['v=spf1 include:a.example a:x.example a:y.example a:z.example -all']})
        s.assertIn('circle',s.j(r,'problems')); s.assertIn('find nothing',s.j(r,'problems')); s.assertEqual(r[1]['facts']['spf_count'][0]['end'],'-all')
    def test_plusall_short_key_cut(s):
        r=run('a.example',{**G,'TXT a.example':['v=spf1 +all'],'TXT k._domainkey.a.example':['p='+der(512)],'TXT c._domainkey.a.example':['p='+der(1024)[:-60]]},'--selector','k','--selector','c','--selector','none')
        t=s.j(r,'problems'); 
        for x in('+all','512 bits',"'c' cannot be read","no key at selector 'none'"): s.assertIn(x,t)
    def test_dmarc(s):
        r=run('a.example',{**G,'TXT _dmarc.a.example':['v=DMARC1; p=none; pct=20; rua=mailto:x@rep.example']}); s.assertIn('rep.example',s.j(r,'problems')); s.assertIn('pct',s.j(r,'weak')); s.assertIn('p=none',s.j(r,'weak'))
        r=run('a.example',{**G,'TXT _dmarc.a.example':['v=DMARC1; p=reject; rua=mailto:x@rep.example'],'TXT a.example._report._dmarc.rep.example':['v=DMARC1']}); s.assertEqual(r[0],0)
        r=run('a.example',{**G,'TXT _dmarc.a.example':['v=DMARC1; p=reject','v=DMARC1; p=none']}); s.assertIn('none of them counts',s.j(r,'problems'))
    def test_subdomain(s):
        r=run('m.a.example',{**G,'TXT m.a.example':['v=spf1 -all'],'TXT _dmarc.a.example':['v=DMARC1; p=reject; sp=none; np=reject; rua=mailto:r@a.example']}); s.assertEqual(r[1]['facts']['dmarc']['policy_here'],'none'); s.assertEqual(r[1]['facts']['dmarc']['org_domain'],'a.example')
    def test_psd(s):
        g={**G,'TXT _dmarc.example':['v=DMARC1; p=none; psd=y']}; r=run('m.a.example',{**g,'MX m.a.example':['0 .']}); s.assertEqual(r[1]['facts']['dmarc']['org_domain'],'a.example')
        g={'MX m.q.example':['1 x.'],'TXT _dmarc.example':['v=DMARC1; p=none; psd=y']}; r=run('m.q.example',g); s.assertEqual(r[1]['facts']['dmarc']['org_domain'],'q.example')
    def test_no_answer(s):
        r=run('a.example',{**G,'TXT a.example':'ERROR'}); s.assertEqual(r[0],3); s.assertFalse(r[1]['facts']['complete']); s.assertNotIn('SPF: no record',s.j(r,'problems')); s.assertIn('TXT a.example',r[1]['facts']['not_checked'])
        r=run('a.example',{'MX a.example':'ERROR','TXT a.example':'ERROR'}); s.assertEqual(r[0],3); s.assertIn("not 'no record'",r[2])
    def test_absent(s):
        r=run('zz.test',G); s.assertEqual(r[0],1); s.assertIn('does not exist',s.j(r,'problems'))
    def test_wrong_use(s):
        for d in('https://a.example','a@a.example','a.example;id','-x'): s.assertEqual(run(d,G)[0],2,d)
        s.assertEqual(run('a.example',G,'--selector','a b')[0],2)
    def test_headers(s):
        m='Authentication-Results: mx.r.example; spf=pass (x) smtp.mailfrom=b@bounce.v.example; dkim=pass header.d=v.example; dmarc=fail header.from=a.example\nFrom: A <a@a.example>\n\nBODYSECRET'
        r=run('a.example',G,'--selector','k',mail=m); s.assertEqual(r[0],1); s.assertEqual(r[1]['facts']['mail']['dmarc_by_these_rules'],'fail'); s.assertNotIn('BODYSECRET',json.dumps(r[1]))
        r=run('a.example',G,'--selector','k',mail=m.replace('header.d=v.example','header.d=m.a.example')); s.assertEqual(r[1]['facts']['mail']['dmarc_by_these_rules'],'pass')
        g={**G,'TXT _dmarc.a.example':['v=DMARC1; p=reject; adkim=s; rua=mailto:r@a.example']}
        r=run('a.example',g,'--selector','k',mail=m.replace('header.d=v.example','header.d=m.a.example')); s.assertEqual(r[1]['facts']['mail']['dmarc_by_these_rules'],'fail')
        r=run('a.example',G,'--selector','k',mail='From: a@a.example\n\nx'); s.assertIn('no Authentication-Results',s.j(r,'problems'))
        r=run('a.example',G,'--selector','k',mail='From: a@a.example, b@b.example\n\nx'); s.assertIn('2 From',s.j(r,'problems'))
    def spf(s,rec,more={}): return run('a.example',{**G,'TXT a.example':[rec],**more})
    def test_broken_spf_is_never_fine(s):
        rows={'v=spf1 ip4=192.0.2.1 -all':'ignored by receivers','v=spf1 ip4:999.1.1.1 -all':'no valid address','v=spf1 ip4: -all':'no valid address','v=spf1 ip6:192.0.2.1 -all':'no valid address',
              'v=spf1 ipv4:192.0.2.1 -all':'not a valid SPF part','v=spf1 include:none.example -all':'no SPF record','v=spf1 include:two.example -all':'2 SPF records','v=spf1 include:a.example -all':'circle',
              'v=spf1 include:l.example -all':'circle','v=spf1 redirect=none.example':'no SPF record','v=spf1 redirect=a.example':'circle','v=spf1 include: -all':'no name','v=spf1 -all ip4:bad':'no valid address',
              'v=spf1 include:n.example -all':'no earlier part','v=spf1 include:'+'x'*70+'.example -all':'no valid name','v=spf1 a:b_d..example -all':'no valid name','v=spf1 redirect=x..y':'no valid name'}
        for rec,word in rows.items():
            r=s.spf(rec,{'TXT two.example':['v=spf1 -all','v=spf1 ~all'],'TXT l.example':['v=spf1 include:a.example -all'],'TXT n.example':['v=spf1 ip4:oops -all']}); s.assertEqual(r[0],1,rec); s.assertIn(word,s.j(r,'problems'),rec)
    def test_good_spf_forms(s):
        for rec in('v=spf1 ip4:192.0.2.0/24 ip6:2001:db8::/32 -all','v=spf1 a/24 mx/24//64 a:a.example/28 ~all','v=spf1 exists:%{i}.x.example -all','v=spf1 redirect=%{d}.s.example','V=SPF1 +Include:S.Example. ?exp=x.example -ALL','v=spf1 foo=bar ip4:192.0.2.1 -all','v=spf1 -all include:none.example'):
            r=s.spf(rec.replace(' ?exp=x.example',''),{'A a.example':['192.0.2.9']}); s.assertEqual(r[0],0,(rec,r[1]['problems']))
        s.assertEqual(s.spf('v=spf1 -all include:none.example')[1]['facts']['spf_count'][0]['lookups'],0)
    def test_deep_and_wide(s):
        for step in('include:c%d.example -all','redirect=c%d.example'):
            g={f'TXT c{i}.example':['v=spf1 '+step%(i+1)] for i in range(1200)}; r=s.spf('v=spf1 '+step%0,g); s.assertEqual(r[0],1); s.assertIn('more than 50',s.j(r,'problems'))
        g={f'TXT w{i}.example':['v=spf1 '+f'include:w{i+1}.example '*8+'-all'] for i in range(14)}; r=s.spf('v=spf1 include:w0.example -all',g); s.assertIn('more than 50',s.j(r,'problems'))
    def test_wildcard_txt_is_no_key(s):
        r=run('a.example',{**G,'TXT google._domainkey.a.example':['v=DMARC1; p=reject'],'TXT dkim._domainkey.a.example':['v=spf1 exp=x -all']},'--selector','k'); s.assertEqual(r[0],0,r[1]); s.assertEqual(len(r[1]['facts']['dkim']),1)
    def test_partial_answers(s):
        r=run('a.example',{**G,'TXT k3._domainkey.a.example':'ERROR','TXT _smtp._tls.a.example':'ERROR'}); s.assertEqual(r[0],0); s.assertEqual(len(r[1]['facts']['not_checked']),2); s.assertIsNone(r[1]['facts']['TLS reports'])
        r=run('a.example',{**G,'TXT s.example':'ERROR'}); s.assertEqual(r[0],3); s.assertIn('too low',r[1]['facts']['not_checked'][0])
        r=run('a.example',{**G,'TXT _dmarc.a.example':'ERROR'}); s.assertEqual(r[0],3); s.assertNotIn('DMARC: no record',s.j(r,'problems'))
        r=run('a.example',{**G,'MX a.example':'ERROR'}); s.assertEqual(r[0],3); s.assertNotIn('never sends',s.j(r,'notes'))
    def plain(s,rec):
        with tempfile.TemporaryDirectory() as d:
            f=os.path.join(d,'r.json')
            with open(f,'w') as h: json.dump(rec,h)
            p=subprocess.run([sys.executable,'-I',S,'a.example','--records',f],capture_output=True,text=True); return p.returncode,p.stdout+p.stderr
    def test_text_output(s):
        c,o=s.plain({**G,'TXT a.example':['v=spf1 include:\x1b]0;x\x07\x1b[2J.example -all']}); s.assertEqual(c,1); s.assertNotIn('\x1b',o); s.assertNotIn('\x07',o)
        c,o=s.plain({**G,'TXT a.example':['v=spf1 '+' '.join(f'ip4:192.0.2.{i}' for i in range(60))+' -all']}); s.assertIn('[cut',o)
        c,o=s.plain({**G,'TXT s.example':'ERROR'}); s.assertEqual(c,3); s.assertIn('NOT complete',o); s.assertNotIn('No problem',o)
        c,o=s.plain(G); s.assertIn('No problem found',o)
    def test_microsoft_header_and_others(s):
        m='Authentication-Results: spf=pass (sender IP is 192.0.2.1)\n smtp.mailfrom=a.example; dkim=none (message not signed)\n header.d=none;dmarc=pass action=none header.from=a.example;compauth=pass reason=100\nFrom: a@a.example\n\nx'
        r=run('a.example',G,'--selector','k',mail=m); s.assertEqual(r[0],0,r[1]); s.assertEqual(r[1]['facts']['mail']['judged_by'],'not named')
        r=run('a.example',G,'--selector','k',mail=m.replace('a@a.example','a@b.example')); s.assertIn('comes from b.example',s.j(r,'weak'))
        r=run('a.example',G,mail='From: a@'+'x.'*9000+'example\n\nx'); s.assertIn('no domain name that this script can judge',s.j(r,'problems'))
    def test_no_policy(s):
        r=run('a.example',{**G,'TXT _dmarc.a.example':['v=DMARC1; rua=mailto:r@a.example']}); s.assertIn('counts as p=none',s.j(r,'problems'))
    def test_r4_spf_broken(s):
        for t in ('a/99','mx/33','mx//129','a:s.example/abc','ptr/24','include:s.example/24','redirect=s.example redirect=s.example','exp=s.example exp=s.example','exists:%{z}.s.example','include:%{i.s.example','include:100%.example','a/08','a:s.example/','exists:s.example/8','redirect=%{z}.example'):
            r=run('a.example',{**G,'A a.example':['192.0.2.9'],'A s.example':['192.0.2.9'],'TXT a.example':[f'v=spf1 {t} -all']}); s.assertEqual(r[0],1,t); s.assertIn('makes SPF an error',s.j(r,'problems'),t)
    def test_r4_spf_fine(s):
        for t in ('a/24','mx/0','a//64','a:s.example/24//128','mx:s.example//0','exists:%{i}._spf.%{d2r.-}.example','include:%{ir}.%{v}.s.example','a:%{d}/24','exists:%{l/}.s.example','a:%%x.s.example','ptr:s.example','include:spf_.s.example','include:-x.s.example','A:S.example./24','x-new=100','redirect=%{d}.s.example'):
            g={**G,'A a.example':['192.0.2.9'],'A s.example':['192.0.2.9'],'MX s.example':['1 a.example.'],'TXT spf_.s.example':['v=spf1 -all'],'TXT -x.s.example':['v=spf1 -all'],'TXT a.example':[f'v=spf1 {t} -all']}
            r=run('a.example',g); s.assertEqual(r[0],0,(t,r[1]['problems']))
    def test_r4_dmarc_sp_np(s):
        for k in ('sp','np'):
            r=run('a.example',{**G,'TXT _dmarc.a.example':[f'v=DMARC1; p=reject; {k}=oops; rua=mailto:r@a.example']}); s.assertEqual(r[0],1); s.assertIn('counts as p=none',s.j(r,'problems')); s.assertEqual(r[1]['facts']['dmarc']['policy_here'],'none')
            r=run('a.example',{**G,'TXT _dmarc.a.example':[f'v=DMARC1; p=reject; {k}=oops']}); s.assertIn('does not count',s.j(r,'problems'))
            r=run('a.example',{**G,'TXT _dmarc.a.example':[f'v=DMARC1; p=Reject; {k}=None; T=Y; rua=mailto:r@a.example']}); s.assertEqual(r[0],0); s.assertIn(k+'=none',s.j(r,'weak')); s.assertIn('t=y',s.j(r,'weak'))
        r=run('a.example',{**G,'TXT _dmarc.a.example':['v=DMARC1; rua=mailto:r@a.example']}); s.assertIn('p= is missing',s.j(r,'problems'))
    def test_r4_parent_away(s):
        r=run('a.example',{**G,'TXT _dmarc.example':'ERROR'}); s.assertEqual(r[0],0,r); s.assertEqual(r[1]['facts']['dmarc']['policy_here'],'reject'); s.assertIn('TXT _dmarc.example',r[1]['facts']['not_checked'])
        r=run('a.example',{**G,'TXT _dmarc.example':'ERROR','TXT _dmarc.a.example':['v=DMARC1; p=reject; rua=mailto:r@rep.test']}); s.assertEqual(r[0],0,r); s.assertIn('rep.test',' '.join(r[1]['facts']['not_checked']))
        r=run('m.a.example',{**G,'MX m.a.example':['1 x.'],'TXT m.a.example':['v=spf1 -all'],'TXT _dmarc.a.example':'ERROR'}); s.assertEqual(r[0],3,r); s.assertEqual(r[1]['facts']['dmarc'],'not checked'); s.assertNotIn('DMARC: no record',s.j(r,'problems'))
        r=run('a.example',{**G,'TXT _dmarc.a.example':'ERROR'}); s.assertEqual(r[0],3); s.assertEqual(r[1]['facts']['dmarc'],'not checked')
    def test_r4_names(s):
        for x in ('a..b','x'*64,'a.','.a',''): s.assertEqual(run('a.example',G,'--selector',x)[0],2,x)
        m='Authentication-Results: mx.r.example; spf=pass smtp.mailfrom=b@münchen.example; dkim=pass header.d=xn--mnchen-3ya.example\nFrom: a@münchen.example\n\nx'
        r=run('xn--mnchen-3ya.example',{'MX xn--mnchen-3ya.example':['1 x.'],'TXT _dmarc.xn--mnchen-3ya.example':['v=DMARC1; p=reject; rua=mailto:r@xn--mnchen-3ya.example']},mail=m); f=r[1]['facts']['mail']; s.assertEqual((f['from'],f['dmarc_by_these_rules']),('xn--mnchen-3ya.example','pass')); s.assertTrue(all(x['lines_up_with_from'] for x in f['results']))
        s.assertEqual(run('straße.example',G)[0],2); s.assertEqual(run('München.example',{'MX xn--mnchen-3ya.example':['1 x.']})[1]['facts']['mx'],['1 x.'])
if __name__=='__main__': unittest.main()
