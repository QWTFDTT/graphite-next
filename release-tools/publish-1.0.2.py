"""Publish only the verified, owner-signed Graphite Next 1.0.2 artifacts."""
import hashlib,json,os,pathlib,re,ssl,struct,subprocess,time,urllib.request,zipfile
R=pathlib.Path.cwd();O=pathlib.Path(os.environ['RUNNER_TEMP'])/'graphite-next-102';O.mkdir(exist_ok=True)
REPO='QWTFDTT/graphite-next';TAG='v1.0.2';CERT='4393a26331007acda834f5e4945e2fdbb6dde3514070584d40ad269b65ade2cf'
def require(value,message):
 if not value:raise RuntimeError(message)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gh(*args):return subprocess.check_output(['gh',*map(str,args)],text=True)
m=json.loads((R/'release/1.0.2/publication.json').read_text())
require((m['repository'],m['tag'],m['version'],m['versionCode'],m['application_id'],m['certificate_sha256'])==(REPO,TAG,'1.0.2',3,'net.graphite.next',CERT),'Unexpected release identity')
require(m['base_url']=='https://195.82.146.67:49443' and re.fullmatch('[a-f0-9]{40}',m['source_commit']),'Unexpected source or artifact endpoint')
expected={f'Graphite-Next-1.0.2-{a}.apk' for a in ('arm64-v8a','armeabi-v7a','x86_64','universal')}|{'Graphite-Next-1.0.2-source.zip','build-report-1.0.2.json','SHA256SUMS.txt'}
require(len(m['files'])==7 and {f['name'] for f in m['files']}==expected,'Unexpected public artifact set')
context=ssl.create_default_context(cafile=str(R/'release/1.0.2/delivery-ca.crt'))
for f in m['files']:
 require(re.fullmatch('[A-Za-z0-9._-]+',f['name']) and re.fullmatch('[a-f0-9]{64}',f['sha256']) and 0<f['bytes']<250*1024*1024,'Unsafe artifact metadata')
 p=O/f['name'];total=0
 with urllib.request.urlopen(m['base_url']+'/'+f['name'],context=context,timeout=120) as response,p.open('wb') as output:
  while chunk:=response.read(1024*1024):
   total+=len(chunk);require(total<=f['bytes'],'Oversized artifact');output.write(chunk)
 require(total==f['bytes'] and sha(p)==f['sha256'],'Artifact digest mismatch: '+f['name'])
 print('Downloaded and hashed:',f['name'],flush=True)
report=json.loads((O/'build-report-1.0.2.json').read_text())
require(report['certificate_sha256']==CERT and report['application_id']=='net.graphite.next' and report['version']=='1.0.2' and report['versionCode']==3,'Signed report identity mismatch')
require(report['signing_state']=='signed and verified with original owner key','Missing owner signature proof')
require(report['jvm']=={'tests':231,'failures':0,'errors':0,'skipped':0} and report['python']=={'tests':221,'result':'passed'},'Missing passing test proof')
require(report['native']['client']['race_tests']==report['native']['server']['race_tests']=='passed' and report['release_lint']=='passed' and report['zipalign_16k']=='passed','Missing native/lint/alignment checks')
require(report['real_phone_acceptance']=='not run' and report['simultaneous_80_workers']=='not confirmed','Device acceptance must not be overstated')
source=O/'Graphite-Next-1.0.2-source.zip';require(sha(source)==report['source_archive_sha256']==m['source_archive_sha256'],'Corresponding source mismatch')
helpers={};documentation_differences={'README.md','RELEASE-NOTES-1.0.2.md'}
with zipfile.ZipFile(source) as z:
 require(z.testzip() is None and z.read('LICENSE'),'Invalid source archive or missing license')
 for name in z.namelist():
  p=pathlib.PurePosixPath(name)
  require(not p.is_absolute() and '..' not in p.parts and p.suffix.lower() not in {'.p12','.jks','.keystore','.key','.pem'} and p.name not in {'signing-credentials.json','local.properties','recovery-note.txt'},'Unsafe/private source archive entry')
  if name.endswith('/'):continue
  if name not in documentation_differences:require((R/name).is_file() and (R/name).read_bytes()==z.read(name),'Published source differs from tested build: '+name)
  if name.startswith('app/src/main/assets/') and name.endswith('.py'):helpers[p.name]=z.read(name)
 require(b'versionCode = 3' in z.read('app/build.gradle.kts') and b'versionName = "1.0.2"' in z.read('app/build.gradle.kts'),'Source version mismatch')
subprocess.run(['git','fetch','--no-tags','--depth=1','origin',m['source_commit']],check=True)
commit=gh('api',f'repos/{REPO}/commits/'+os.environ['GITHUB_SHA'],'--jq','.sha').strip();require(commit==os.environ['GITHUB_SHA'],'Publication commit mismatch')
allowed={'README.md','CHANGELOG.md','RELEASE-NOTES-1.0.2.md','docs/releases/1.0.2.md','release/1.0.2/publication.json','release/1.0.2/delivery-ca.crt','release-tools/publish-1.0.2.py','.github/workflows/publish-release-102.yml'}
changed=set(subprocess.check_output(['git','diff','--name-only',m['source_commit'],commit],text=True).splitlines());require(changed<=allowed,'Product changed after verified source commit')
tools=pathlib.Path(os.environ['ANDROID_HOME'])/'build-tools/37.0.0';seen=set();signed={x['name']:x for x in report['signed_apks']}
for f in m['files']:
 if not f['name'].endswith('.apk'):continue
 p=O/f['name'];require(f['sha256']==signed[f['name']]['sha256'],'APK differs from signed build proof')
 text=subprocess.check_output([str(tools/'apksigner'),'verify','--verbose','--print-certs',str(p)],text=True)
 require({v.lower() for v in re.findall(r'certificate SHA-256 digest:\s*([a-fA-F0-9]{64})',text)}=={CERT} and re.search(r'^Number of signers:\s*1\s*$',text,re.M),'Wrong APK signer')
 text=subprocess.check_output([str(tools/'aapt'),'dump','badging',str(p)],text=True);require("package: name='net.graphite.next' versionCode='3' versionName='1.0.2'" in text and "application-label:'Graphite Next'" in text,'Wrong APK identity')
 subprocess.run([str(tools/'zipalign'),'-c','-P','16','4',str(p)],check=True,stdout=subprocess.DEVNULL)
 with zipfile.ZipFile(p) as z:
  require(z.testzip() is None,'Corrupt APK ZIP')
  abis=set()
  for name in z.namelist():
   require('__pycache__' not in name and not name.endswith('.pyc'),'Generated Python cache in APK')
   if not name.startswith('lib/') or not name.endswith('/libclient.so'):continue
   b=z.read(name);abi=name.split('/')[1];abis.add(abi);require(b[:4]==b'\x7fELF' and struct.unpack_from('<H',b,18)[0]=={'arm64-v8a':183,'armeabi-v7a':40,'x86_64':62}[abi],'Wrong native ABI')
   if b[4]==2:off=struct.unpack_from('<Q',b,32)[0];size,count=struct.unpack_from('<HH',b,54);ao=48;fmt='<Q'
   else:off=struct.unpack_from('<I',b,28)[0];size,count=struct.unpack_from('<HH',b,42);ao=28;fmt='<I'
   aligns=[struct.unpack_from(fmt,b,off+i*size+ao)[0] for i in range(count) if struct.unpack_from('<I',b,off+i*size)[0]==1];require(aligns and min(aligns)>=16384,'Native ELF is not 16 KB aligned')
   require('поздняя ошибка авторизации проигнорирована'.encode() in b,'Missing backported stale-auth guard')
  supported={'arm64-v8a','armeabi-v7a','x86_64'};variant='universal' if abis==supported else next(iter(abis)) if len(abis)==1 and abis<=supported else None
  require(variant and variant not in seen and f['name']==f'Graphite-Next-1.0.2-{variant}.apk','APK ABI variant mismatch');seen.add(variant)
  require(json.loads(z.read('assets/server-update.json'))==report['embedded_server'],'Embedded server manifest mismatch')
  for name in ('server','server-arm64'):require(hashlib.sha256(z.read('assets/'+name)).hexdigest()==report['embedded_server']['sha256'][name],'Embedded server hash mismatch')
  for name,data in helpers.items():require(z.read('assets/'+name)==data,'Embedded Python helper differs from source')
 print('Verified owner signature, identity, ABI and embedded source:',f['name'],flush=True)
require(seen=={'arm64-v8a','armeabi-v7a','x86_64','universal'},'Missing APK variant')
checks=dict(line.split('  ',1)[::-1] for line in (O/'SHA256SUMS.txt').read_text().splitlines());require(set(checks)==expected-{'SHA256SUMS.txt'},'Incomplete checksum list')
for name,digest in checks.items():require(sha(O/name)==digest,'Checksum mismatch')
# Require the independently rerun GitHub native/Python CI at the exact source commit.
for attempt in range(120):
 runs=json.loads(gh('api',f'repos/{REPO}/commits/{m["source_commit"]}/check-runs'))['check_runs'];ci=[x for x in runs if x['name']=='native-and-python']
 if ci and ci[0]['status']=='completed':require(ci[0]['conclusion']=='success','Source CI did not pass');break
 if attempt==119:raise RuntimeError('Timed out waiting for source CI')
 time.sleep(5)
print('Source CI passed at',m['source_commit'],flush=True)
releases=json.loads(gh('api',f'repos/{REPO}/releases?per_page=100'));require(not any(x['tag_name']==TAG for x in releases),'Release/draft already exists; refusing to overwrite')
subprocess.run(['gh','release','create',TAG,*[str(O/f['name']) for f in m['files']],'--repo',REPO,'--target',commit,'--title','Graphite Next 1.0.2 — восстановление каналов','--notes-file',str(R/'RELEASE-NOTES-1.0.2.md'),'--draft'],check=True)
for attempt in range(30):
 release=next(x for x in json.loads(gh('api',f'repos/{REPO}/releases?per_page=100')) if x['tag_name']==TAG)
 if len(release['assets'])==7 and all(x.get('digest') for x in release['assets']):break
 time.sleep(3)
require(release['draft'] and not release['prerelease'],'Expected private draft until upload verification')
byname={f['name']:f for f in m['files']};require({a['name'] for a in release['assets']}==set(byname),'Uploaded asset set mismatch')
labels={'arm64-v8a':'ARM64 — большинство современных телефонов','armeabi-v7a':'ARMv7 — 32-битные устройства','x86_64':'x86_64 — совместимые устройства и эмуляторы','universal':'Universal — все три архитектуры'}
for a in release['assets']:
 require(a['size']==byname[a['name']]['bytes'] and a['digest']=='sha256:'+byname[a['name']]['sha256'],'Uploaded digest mismatch')
 label=next((v for k,v in labels.items() if a['name'].endswith('-'+k+'.apk')),None)
 if label is None:label='Исходники сборки · GPLv3' if a['name'].endswith('-source.zip') else 'Результаты проверок сборки' if a['name'].endswith('.json') else 'Контрольные суммы SHA-256'
 gh('api','--method','PATCH',f'repos/{REPO}/releases/assets/{a["id"]}','-f','label='+label)
gh('api','--method','PATCH',f'repos/{REPO}/releases/{release["id"]}','-F','draft=false','-F','prerelease=false','-f','make_latest=true')
latest=json.loads(gh('api',f'repos/{REPO}/releases/latest'));require(latest['id']==release['id'] and not latest['draft'] and not latest['prerelease'],'Stable latest release verification failed')
print('PUBLISHED_AND_VERIFIED',latest['html_url'],flush=True)
with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:f.write('## Graphite Next 1.0.2\n\nPublished all four owner-signed APKs, corresponding source, build proof and SHA-256 sums. Original signing key never entered GitHub.\n\n'+latest['html_url']+'\n')
