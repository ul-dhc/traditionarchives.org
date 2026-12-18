#!/usr/bin/env python3
"""Package the reviewed site at a GitHub Pages root or project subpath."""
from pathlib import Path
import argparse,re,shutil

REVIEW='/previews/resource-catalogue/'
ROUTES=['index.html','news/index.html','archives/index.html','publications/index.html','resources/digital-resources/index.html','resources/datasets/index.html']

def prepare(source,output,base_path=''):
 source=Path(source).resolve();output=Path(output).resolve()
 if source==output or source in output.parents or output in source.parents:
  raise ValueError('Build and deployment directories must be separate')
 base='/' + base_path.strip('/') + '/' if base_path.strip('/') else '/'
 output.mkdir(parents=True,exist_ok=True)
 shutil.copytree(source,output,dirs_exist_ok=True)
 for asset in (source/REVIEW.strip('/')).rglob('*'):
  if asset.is_file() and asset.suffix!='.html':
   target=output/asset.relative_to(source/REVIEW.strip('/'));target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(asset,target)
 for route in ROUTES:
  page=output/route;page.parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(source/REVIEW.strip('/')/route,page)
 def absolute(url):
  if not url.startswith('/') or url.startswith('//'):return url
  if url.startswith(REVIEW):return base+url[len(REVIEW):]
  return base+url.lstrip('/')
 for page in output.rglob('*.html'):
  text=page.read_text()
  text=re.sub(r'\b(href|src|action|poster)="([^"]*)"',lambda m:m[1]+'="'+absolute(m[2])+'"',text)
  # The photo/data payload may also contain local root-relative asset references.
  text=text.replace('"/assets/','"'+base+'assets/').replace('"/data/','"'+base+'data/')
  page.write_text(text)
 # Historical preview-only graph script uses an absolute asset directory.
 for script in output.rglob('*.js'):
  text=script.read_text()
  text=text.replace("'/assets/", "'"+base+'assets/').replace('"/assets/','"'+base+'assets/')
  script.write_text(text)
 (output/'.nojekyll').touch()
 print(f'Prepared GitHub Pages site at {base}: {output}')

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--input',type=Path,default=Path('outputs/traditionarchives-site'))
 parser.add_argument('--output',type=Path,default=Path('_site'))
 parser.add_argument('--base-path',default='')
 args=parser.parse_args();prepare(args.input,args.output,args.base_path)
