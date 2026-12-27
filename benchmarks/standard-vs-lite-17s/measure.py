import numpy as np,sys,subprocess,json,hashlib,pathlib,soundfile as sf,shutil
sys.path.insert(0,str(pathlib.Path.cwd()/'scripts'))
from verify_mix import analyze
p=pathlib.Path(sys.argv[1])
files={'input':'clip.wav','lite_vocal':'lite/sep/htdemucs/song/vocals.wav','standard_vocal':'standard/sep/song/vocals.wav','standard_lead':'standard/sep/kara/vocals/Vocals.wav','standard_harmony':'standard/sep/kara/vocals/instrumental.wav','lite_inst':'lite/sep/htdemucs/song/no_vocals.wav','standard_inst':'standard/sep/song/instrumental.wav'}
ff=shutil.which('ffmpeg')
print(ff)
data={}
tracks={}
for key,path in files.items():
 f=p/path
 a=analyze(str(f))
 z=subprocess.run([ff,'-hide_banner','-nostats','-i',str(f),'-af','loudnorm=I=-20:TP=-2:LRA=11:print_format=json','-f','null','-'],capture_output=True,check=True).stderr.decode('utf8',errors='replace')
 res=json.loads(z[z.rindex('{'):z.rindex('}')+1])
 x,s=sf.read(f)
 tracks[key]=x
 data[key]=dict(seconds=a['seconds'],LUFS=float(res['input_i']),dBTP=float(res['input_tp']),rms_db=a['rms_db'],stereo_corr=a['stereo_corr'],skill_LUFS=a['lufs'],skill_peak_est=a['true_peak_db'])
 print(key,data[key])
 if key=='standard_harmony':print('harmony',np.round(10*np.log10(np.mean(x.reshape(17,-1)**2,1)),1))
(p/'metrics.json').write_text(json.dumps(data,indent=2))
for k in ('lite','standard'):
 x,s=sf.read(p/k/'work/song.wav',dtype='float32')
 assert np.array_equal(x,sf.read(p/'clip.wav',dtype='float32')[0])
 print('PCM',k,hashlib.sha256(x.tobytes()).hexdigest())
for label,keys in [('vocals',['lite_vocal','standard_vocal','standard_lead']),('backing',['lite_inst','standard_inst'])]:
 clips=[]
 for k in keys:
  x=tracks[k].copy()*10**((-21-data[k]['LUFS'])/20)
  x[:17640]*=np.sin(np.linspace(0,np.pi/2,17640))[:,None]**2
  x[-11025:]*=np.cos(np.linspace(0,np.pi/2,11025))[:,None]**2
  if clips:clips.append(np.zeros((s,2)))
  clips.append(x)
 y=np.vstack(clips)
 sf.write(p/(label+'.wav'),y/max(1,abs(y).max()/.92),s,subtype='PCM_24')
 subprocess.run([ff,'-loglevel','error','-y','-i',str(p/(label+'.wav')),'-b:a','256k',str(p/(label+'.mp3'))],check=True)


