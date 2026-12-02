"""Read per-student external configuration without putting values on the command line."""
import os,sys,pathlib
config=pathlib.Path(sys.argv[1]);env=os.environ.copy()
for line in config.read_text(encoding='utf-8-sig').splitlines():
 if line.strip() and not line.lstrip().startswith('#') and '=' in line:
  k,v=line.split('=',1);env[k.strip()]=v.strip().strip('"').strip("'")
os.execvpe(sys.argv[2],sys.argv[2:],env)
