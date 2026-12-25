import subprocess,json
for i,(t,line) in enumerate(json.load(open("lines.json"))):
 subprocess.run(["say","-v","Tingting","-r","191","-o",f"v{i}.aiff",line],check=True)

