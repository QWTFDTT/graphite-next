import hashlib,json,os,pathlib,re,ssl,subprocess,time,urllib.request,zipfile
R=pathlib.Path.cwd();O=pathlib.Path(os.environ['RUNNER_TEMP'])/'verified-release';O.mkdir(exist_ok=True)
CERT='4393a26331007acda834f5e4945e2fdbb6dde3514070584d40ad269b65ade2cf';REPO='QWTFDTT/graphite-next';TAG='v1.0.1'
def ok(value,message):
 if not value:raise RuntimeError(message)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gh(*args):return subprocess.check_output(['gh',*map(str,args)],text=True)
m=json.loads((R/'release/publication.json').read_text())
ok(m['repository']==REPO and m['tag']==TAG and m['application_id']=='net.graphite.next' and m['version']=='1.0.1' and m['versionCode']==2 and m['certificate_sha256']==CERT,'Wrong release identity')
ok(m['base_url']=='https://195.82.146.67:49443' and re.fullmatch('[0-9a-f]{40}',m['source_commit']),'Unexpected delivery or source')
expected={f'Graphite-Next-1.0.1-{a}.apk' for a in ('arm64-v8a','armeabi-v7a','x86_64','universal')}|{'Graphite-Next-1.0.1-source.zip','build-report.json','SHA256SUMS.txt'}
ok(len(m['files'])==7 and {f['name'] for f in m['files']}==expected,'Wrong public file set; private backups must never be published')
context=ssl.create_default_context(cafile=str(R/'bootstrap/delivery-ca.crt'))
for f in m['files']:
 ok(re.fullmatch('[A-Za-z0-9._-]+',f['name']) and re.fullmatch('[a-f0-9]{64}',f['sha256']) and 0<f['bytes']<250*1024*1024,'Unsafe asset metadata')
 p=O/f['name'];total=0
 with urllib.request.urlopen(m['base_url']+'/'+f['name'],context=context,timeout=120) as response,p.open('wb') as output:
  while chunk:=response.read(1024*1024):
   total+=len(chunk);ok(total<=f['bytes'],'Oversized artifact');output.write(chunk)
 ok(total==f['bytes'] and sha(p)==f['sha256'],'Artifact digest mismatch')
report=json.loads((O/'build-report.json').read_text())
ok(report['source_commit']==m['source_commit'] and report['certificate_sha256']==CERT and report['application_id']==m['application_id'],'Wrong signed build proof')
ok(report['jvm']['tests']>0 and report['jvm']['failures']==report['jvm']['errors']==0 and report['python']['tests']==206 and report['python']['failures']==report['python']['errors']==0,'Tests did not pass')
for name in ('client_race_tests','server_race_tests','android_release_build','android_release_lint','zipalign_16k','embedded_assets_and_corresponding_source'):ok(report[name]=='passed','Missing check: '+name)
source=O/'Graphite-Next-1.0.1-source.zip';ok(sha(source)==report['source_archive_sha256'],'Corresponding source mismatch')
helpers={}
with zipfile.ZipFile(source) as z:
 ok(z.read('LICENSE') and b'applicationId = "net.graphite.next"' in z.read('app/build.gradle.kts'),'Missing GPL/source identity')
 for name in z.namelist():
  p=pathlib.PurePosixPath(name);ok(not p.is_absolute() and '..' not in p.parts and p.suffix not in ('.p12','.jks','.keystore','.key'),'Private/unsafe source entry')
  if name.startswith('app/src/main/assets/') and name.endswith('.py'):helpers[p.name]=z.read(name)
tools=pathlib.Path(os.environ['ANDROID_HOME'])/'build-tools/37.0.0';seen=set()
for f in m['files']:
 if not f['name'].endswith('.apk'):continue
 p=O/f['name'];text=subprocess.check_output([str(tools/'apksigner'),'verify','--verbose','--print-certs',str(p)],text=True)
 ok({v.lower() for v in re.findall(r'certificate SHA-256 digest:\s*([a-fA-F0-9]{64})',text)}=={CERT} and re.search(r'^Number of signers:\s*1\s*$',text,re.M),'APK signer mismatch')
 text=subprocess.check_output([str(tools/'aapt'),'dump','badging',str(p)],text=True)
 ok("package: name='net.graphite.next' versionCode='2' versionName='1.0.1'" in text and "application-label:'Graphite Next'" in text,'APK package/version mismatch')
 subprocess.run([str(tools/'zipalign'),'-c','-P','16','4',str(p)],check=True,stdout=subprocess.DEVNULL)
 with zipfile.ZipFile(p) as z:
  abis={n.split('/')[1] for n in z.namelist() if n.startswith('lib/') and n.endswith('/libclient.so')};supported={'arm64-v8a','armeabi-v7a','x86_64'};abi='universal' if abis==supported else next(iter(abis)) if len(abis)==1 and abis<=supported else None
  ok(abi and abi not in seen and f['name']==f'Graphite-Next-1.0.1-{abi}.apk','APK ABI mismatch');seen.add(abi)
  ok(json.loads(z.read('assets/server-update.json'))==report['server'],'Embedded manifest mismatch')
  for name in ('server','server-arm64'):ok(hashlib.sha256(z.read('assets/'+name)).hexdigest()==report['server']['sha256'][name],'Embedded server mismatch')
  for name,data in helpers.items():ok(z.read('assets/'+name)==data,'Embedded source mismatch')
ok(seen=={'arm64-v8a','armeabi-v7a','x86_64','universal'},'Missing ABI')
checks=dict(line.split('  ',1)[::-1] for line in (O/'SHA256SUMS.txt').read_text().splitlines());ok(set(checks)==expected-{'SHA256SUMS.txt'},'Wrong checksum set')
for name,digest in checks.items():ok(sha(O/name)==digest,'Checksum mismatch')
ok(gh('api',f'repos/{REPO}/commits/'+m['source_commit'],'--jq','.sha').strip()==m['source_commit'],'Source commit does not exist')
releases=json.loads(gh('api',f'repos/{REPO}/releases?per_page=100'));ok(not any(r['tag_name']==TAG for r in releases),'Refusing to overwrite an existing release or draft')
# GitHub's repository token publishes at its own approved workflow commit.
# Refuse any change to product/test sources since the exact built commit.
subprocess.run(['git','fetch','--no-tags','--depth=1','origin',m['source_commit']],check=True)
publication_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
ok(publication_commit==os.environ['GITHUB_SHA'],'Checkout does not match approved workflow commit')
changed=set(subprocess.check_output(['git','diff','--name-only',m['source_commit'],publication_commit],text=True).splitlines())
publication_only={'release/publication.json','release-tools/publish-initial.py','.github/workflows/publish-initial.yml','bootstrap/delivery-ca.crt','.github/workflows/publication-diagnostics.yml','diagnostics/latest-publication-error.txt'}
ok(changed<=publication_only,'Product source changed since tests: refusing publication without a new build')
notes=O/'release-notes.md'
notes.write_text((R/'RELEASE-NOTES-1.0.1.md').read_text()+'\nBuild provenance: tested/built source '+m['source_commit']+'. Publication tag '+publication_commit+' has identical product and test sources; differences are allowlisted publication infrastructure only.\n')
subprocess.run(['gh','release','create',TAG,*[str(O/f['name']) for f in m['files']],'--repo',REPO,'--target',publication_commit,'--title','Graphite Next 1.0.1 — лимит пользователей и отвязка устройств','--notes-file',str(notes),'--draft'],check=True)
release=None
for attempt in range(20):
 releases=json.loads(gh('api',f'repos/{REPO}/releases?per_page=100'));release=next(r for r in releases if r['tag_name']==TAG)
 if len(release['assets'])==7 and all(a.get('digest') for a in release['assets']):break
 time.sleep(3)
ok(release['draft'] and not release['prerelease'],'Expected private draft until upload verification')
byname={f['name']:f for f in m['files']};ok({a['name'] for a in release['assets']}==set(byname),'Uploaded asset set mismatch')
for a in release['assets']:ok(a['size']==byname[a['name']]['bytes'] and a['digest']=='sha256:'+byname[a['name']]['sha256'],'Uploaded asset digest mismatch')
gh('api','--method','PATCH',f"repos/{REPO}/releases/{release['id']}",'-F','draft=false','-F','prerelease=false','-f','make_latest=true')
latest=json.loads(gh('api',f'repos/{REPO}/releases/latest'));ok(latest['id']==release['id'] and not latest['draft'] and not latest['prerelease'],'Latest verification failed')
print('Published and verified:',latest['html_url'])
for technical_tag in ('build-1.0.1','server-fix-1.0.1'):
 cleanup=subprocess.run(['gh','release','delete',technical_tag,'--repo',REPO,'--cleanup-tag','--yes'])
 if cleanup.returncode:print('Stable release is published; technical staging cleanup needs attention:',technical_tag)
