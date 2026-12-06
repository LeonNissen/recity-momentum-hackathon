"""Verify and concatenate complete global-frame ranges before atomic delivery."""
import argparse
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source,'sha256').hexdigest()


def assemble(folders, output, target, expected_frames=3600):
    output.mkdir(parents=True)
    original=Path('/Users/felix/Downloads/seattle-flythrough-2min.mp4')
    original_hash=sha(original) if original.exists() else None
    parts=[]
    for folder in folders:
        receipt=json.loads((folder/'receipt.json').read_text())
        for batch in receipt['batches']:
            assert not batch['errors'] and not batch['failures']
            assert batch['source_width']==3840 and batch['source_height']==2160
            assert batch['stream']['detailLoaded']==batch['stream']['coarseTotal']==batch['stream']['detailResident']
            assert len(batch['frame_hashes'])==batch['frames']==batch['end']-batch['start']
            job=next(j for j in receipt['jobs'] if j['start']==batch['start'] and j['end']==batch['end'])
            part=folder/f'part-{job["batch"]:02d}.mp4'
            parts.append((batch['start'],batch['end'],part,batch))
    parts.sort(key=lambda p:p[0])
    cursor=0
    for start,end,part,batch in parts:
        assert start==cursor and end>start,(cursor,start,end)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(part)],text=True))
        video=probe['streams'][0]
        assert len(probe['streams'])==1 and video['width']==1920 and video['height']==1080
        assert video['avg_frame_rate']=='30/1' and int(video['nb_read_frames'])==end-start
        cursor=end
    assert cursor==expected_frames,cursor
    playlist=output/'parts.txt'
    # Paths are locally constructed and reject concat syntax metacharacters.
    assert all("'" not in str(p[2]) and '\n' not in str(p[2]) for p in parts)
    playlist.write_text(''.join(f"file '{part.resolve()}'\n" for _,_,part,_ in parts))
    movie=output/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-n','-f','concat','-safe','0','-i',str(playlist),
                    '-c','copy','-movflags','+faststart',str(movie)],check=True,timeout=180)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)],text=True))
    video=probe['streams'][0]
    assert len(probe['streams'])==1 and video['width']==1920 and video['height']==1080 and video['avg_frame_rate']=='30/1'
    assert int(video['nb_read_frames'])==expected_frames and abs(float(probe['format']['duration'])-expected_frames/30)<.0001
    with (output/'decode.log').open('w') as log:
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-f','null','-'],stderr=log,check=True,timeout=180)
    (output/'probe.json').write_text(json.dumps(probe,indent=2))
    receipt={'target':str(target),'source_movie':str(movie),'sha256':sha(movie),'bytes':movie.stat().st_size,
             'width':1920,'height':1080,'fps':30,'frames':expected_frames,'seconds':expected_frames/30,'decode_errors':0,
             'original_movie_sha256':original_hash,'original_unchanged':not original_hash or sha(original)==original_hash,
             'gpu_hardware':sorted({p[3]['hardware'] for p in parts}),
             'ranges':[[a,b] for a,b,_,_ in parts],'source_native':[3840,2160],
             'frame_hashes':[h for _,_,_,b in parts for h in b['frame_hashes']]}
    assert receipt['original_unchanged']
    (output/'verification.json').write_text(json.dumps(receipt,indent=2))
    # A separate explicit publish invocation follows visual inspection.
    return receipt


def publish(output,target):
    receipt=json.loads((output/'verification.json').read_text())
    movie=Path(receipt['source_movie'])
    assert sha(movie)==receipt['sha256']
    original=Path('/Users/felix/Downloads/seattle-flythrough-2min.mp4')
    if receipt['original_movie_sha256']:
        assert sha(original)==receipt['original_movie_sha256']
    assert target.resolve()!=original.resolve() and target.name!='seattle-flythrough-2min.mp4'
    target.parent.mkdir(parents=True,exist_ok=True)
    stage=target.with_name(f'{target.stem}-{time.time_ns()}.pending')
    shutil.copyfile(movie,stage)
    stage.replace(target)
    assert sha(target)==receipt['sha256']
    (output/'delivery.json').write_text(json.dumps(receipt,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',action='append',type=Path,default=[])
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--target',type=Path,default=Path('/Users/felix/Downloads/seattle-flythrough-2min-hq.mp4'))
    parser.add_argument('--publish',action='store_true')
    parser.add_argument('--frames',type=int,default=3600)
    args=parser.parse_args()
    if args.publish:
        publish(args.output,args.target)
    else:
        print(json.dumps(assemble(args.folder,args.output,args.target,args.frames),indent=2))
