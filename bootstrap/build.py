import hashlib,json,os,pathlib,re,stat,subprocess,sys,urllib.request,ssl,zipfile,xml.etree.ElementTree as ET
R=pathlib.Path.cwd();OUT=pathlib.Path(os.environ['RUNNER_TEMP'])/'graphite-next-build';OUT.mkdir(exist_ok=True)
def require(ok,message):
 if not ok:raise RuntimeError(message)
subprocess.run(['git','config','user.name','github-actions[bot]'],check=True)
subprocess.run(['git','config','user.email','41898282+github-actions[bot]@users.noreply.github.com'],check=True)
if sys.argv[1]=='import' and (R/'go.mod').is_file():
 require('applicationId = "net.graphite.next"' in (R/'app/build.gradle.kts').read_text(),'Wrong application')
 print('Using the committed Graphite Next source already present in this checkout.')
 sys.exit(0)
if sys.argv[1]=='import':
 m=json.loads((R/'bootstrap/source.json').read_text());p=OUT/'input-source.zip'
 context=ssl.create_default_context(cafile=str(R/'bootstrap/delivery-ca.crt'))
 with urllib.request.urlopen(m['url'],context=context,timeout=120) as response:p.write_bytes(response.read(m['bytes']+1))
 require(p.stat().st_size==m['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256'],'Source hash mismatch')
 with zipfile.ZipFile(p) as z:
  for member in z.infolist():
   path=pathlib.PurePosixPath(member.filename)
   require(not path.is_absolute() and '..' not in path.parts and path.parts and path.parts[0] not in ('.git','bootstrap'),'Unsafe archive path')
   require(not stat.S_ISLNK(member.external_attr>>16),'No symlinks accepted')
   if path.parts[0]=='.github':continue
   target=R.joinpath(*path.parts)
   if member.is_dir():target.mkdir(parents=True,exist_ok=True);continue
   target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(member));target.chmod(0o755 if (member.external_attr>>16)&0o111 else 0o644)
 require('applicationId = "net.graphite.next"' in (R/'app/build.gradle.kts').read_text(),'Wrong application')
 subprocess.run(['git','config','user.name','github-actions[bot]'],check=True);subprocess.run(['git','config','user.email','41898282+github-actions[bot]@users.noreply.github.com'],check=True)
 subprocess.run(['git','add','--all'],check=True);subprocess.run(['git','commit','-m','Import Graphite Next 1.0.0 source, GPL license and upstream attribution'],check=True);subprocess.run(['git','push','origin','HEAD:main'],check=True)
 print('SHA-256-pinned source safely imported. No private key was requested or imported.')
elif sys.argv[1]=='stage':
 files=sorted((R/'app/build/outputs/apk/release').glob('*.apk'));require(len(files)==4,'Four unsigned APKs are required')
 totals={key:0 for key in ('tests','failures','errors','skipped')}
 reports=list((R/'app/build/test-results').rglob('TEST-*.xml'));require(reports,'Missing JVM reports')
 for p in reports:
  root=ET.parse(p).getroot()
  for key in totals:totals[key]+=int(root.get(key,'0'))
 require(totals['tests']>0 and totals['failures']==0 and totals['errors']==0,'JVM tests failed')
 lint=ET.parse(R/'app/build/reports/lint-results-release.xml').getroot()
 require(not any(item.get('severity') in ('Fatal','Error') for item in lint.findall('issue')),'Lint has errors')
 python_log=(pathlib.Path(os.environ['RUNNER_TEMP'])/'next-python.log').read_text();match=re.search(r'Ran (\d+) tests? in',python_log)
 require(match and '\nOK\n' in python_log,'Missing successful Python test results')
 require((pathlib.Path(os.environ['RUNNER_TEMP'])/'next-client-race.ok').exists() and (pathlib.Path(os.environ['RUNNER_TEMP'])/'next-server-race.ok').exists(),'Missing native tests')
 require(not any('__pycache__' in name or name.endswith('.pyc') for f in files for name in zipfile.ZipFile(f).namelist()),'Python cache inside APK')
 subprocess.run(['git','add','--all'],check=True)
 if subprocess.run(['git','diff','--cached','--quiet']).returncode:
  subprocess.run(['git','commit','-m','Record exact source inputs after verified release build'],check=True);subprocess.run(['git','push','origin','HEAD:main'],check=True)
 commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 subprocess.run(['git','archive','--format=zip','--output',str(OUT/'Graphite-Next-1.0.0-source.zip'),'HEAD'],check=True)
 report={'application_id':'net.graphite.next','version':'1.0.0','versionCode':1,'expected_certificate_sha256':'4393a26331007acda834f5e4945e2fdbb6dde3514070584d40ad269b65ade2cf','signing_state':'unsigned; owner signing required','source_commit':commit,'workflow_run':os.environ['GITHUB_RUN_ID'],'jvm':totals,'python':{'tests':int(match[1]),'failures':0,'errors':0},'client_race_tests':'passed','server_race_tests':'passed','android_release_build':'passed','android_release_lint':'passed','server':json.loads((R/'app/src/main/assets/server-update.json').read_text()),'go_version':subprocess.check_output(['go','version'],text=True).strip(),'device_tests':'Not performed: physical phones, Xiaomi/HyperOS, four-hour VK/TURN, network changes, battery and speed.'}
 (OUT/'build-report-unsigned.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 with zipfile.ZipFile(OUT/'Graphite-Next-1.0.0-UNSIGNED-BUILD.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:z.write(p,'unsigned/'+p.name)
  z.write(OUT/'Graphite-Next-1.0.0-source.zip','Graphite-Next-1.0.0-source.zip');z.write(OUT/'build-report-unsigned.json','build-report-unsigned.json')
 print(json.dumps({'source_commit':commit,'jvm':totals,'python':report['python']}))
else:raise SystemExit('Unknown mode')
