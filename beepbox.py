import numpy as np
import wave as wavelib
import time


easingFunctions=["trig", "lin"]


def noteToFrequency(noteID:int):
    return 440.0*2**((noteID-69)/12)

def trigEasing(t):
    return np.sin(t*np.pi*0.5)**2
    
    
class Envelope:
    def __init__(self, attack=0.05, release=0.075, attackEasing="trig", releaseEasing="lin"):
        self.attack=attack
        self.release=release
        self.attackEasing=attackEasing
        self.releaseEasing=releaseEasing
        if self.attack + self.release > 1:
            raise ValueError("attack + release must be <= 1")
    
    def generateAmplitude(self, length):
        amplitude=np.zeros(length).astype(np.float32)
        l1=int(self.attack*length)
        l3=int(self.release*length)
        l2=length-l1-l3
        if self.attack>0 and self.attackEasing in easingFunctions:
            t1 = np.linspace(0, 1, l1, endpoint=False)
            if self.attackEasing=="lin":
                amplitude[0:l1]=t1
            elif self.attackEasing=="trig":
                amplitude[0:l1]=trigEasing(t1)
            else:
                amplitude[0:l1]=1
        if l2>0:
            amplitude[l1:l1+l2]=1
        if self.release>0 and self.releaseEasing in easingFunctions:
            t3 = np.linspace(1, 0, l3, endpoint=False)
            st=l1+l2
            if self.attackEasing=="lin":
                amplitude[st:st+l3]=t3
            elif self.attackEasing=="trig":
                amplitude[st:st+l3]=trigEasing(t3)
            else:
                amplitude[st:st+l3]=1
        return amplitude


class Wave:
    def __init__(self, sampleRate:int=44100, startOffset:float=0.5, endOffset:float=1):
        self.sampleRate = sampleRate
        self.noteData = []
        self.startOffset=startOffset
        self.endOffset=endOffset
    
    def reset(self, sampleRate:int=44100, startOffset:float=0.5, endOffset:float=1):
        self.__init__(sampleRate, startOffset, endOffset)
        
    def addNote(self, note:int, timestamp:float, duration:float, type:str, volume:float, easing: Envelope):
        self.noteData.append({"note":note, "timestamp":timestamp, "type":type, "duration":duration, "volume":volume, "easing": easing})
    
    
    def initWave(self):
        self.noteData=sorted(self.noteData, key=lambda note: note["timestamp"])
        duration=0
        for i in self.noteData:
            duration=max(duration, i["timestamp"]+i["duration"])
        
        duration+=self.startOffset+self.endOffset
        totalDuration=int(duration*self.sampleRate)
        self.wave=np.zeros(totalDuration).astype(np.float32)
        
        volumes=[]
        for i in self.noteData:
            volumes.append({"state":True, "volume":i["volume"],"time":i["timestamp"]})
            volumes.append({"state":False, "volume":i["volume"],"time":i["timestamp"]+i["duration"]})
                
        volumes=sorted(volumes, key=lambda volume: volume["time"])
        maxVolume, curVolume=0,0
        for i in volumes:
            if i["state"]:
                curVolume+=i["volume"]
                maxVolume=max(curVolume, maxVolume)
            else:
                curVolume-=i["volume"]
        self.maxVolume=maxVolume
        
        
    def generateWave(self):
        self.initWave()
        for i in self.noteData:
            self.generateSingleWave(i["type"], i["note"], i["timestamp"], i["duration"], i["volume"], i["easing"])
            #if i["type"]=="sine":
            #    self.generateSine(i["note"], i["timestamp"]+self.startOffset, i["duration"], i["volume"], i["easing"])
            #elif i["type"]=="square":
            #    self.generateSquare(i["note"], i["timestamp"]+self.startOffset, i["duration"], i["volume"], i["easing"])
            #elif i["type"]=="triangle":
            #    self.generateTriangle(i["note"], i["timestamp"]+self.startOffset, i["duration"], i["volume"], i["easing"])
            #elif i["type"]=="sawtooth":
            #    self.generateSawtooth(i["note"], i["timestamp"]+self.startOffset, i["duration"], i["volume"], i["easing"])
        
        self.finishWave()
        
        
    def generateSingleWave(self, type, note, start, duration, volume, easing: Envelope):
        dur=int(self.sampleRate * duration)
        freq=noteToFrequency(note)
        t = np.linspace(0, duration, dur, endpoint=False)
        amp=easing.generateAmplitude(dur)
        
        if type=="sine":
            wav=np.sin(2*np.pi*freq*t)
        elif type=="square":
            wav=np.sign(2*((freq*t)%1)-1)
        elif type=="triangle":
            phase=(freq*t)%1
            wav=4*np.abs(phase-0.5)-1
        elif type=="sawtooth":
            wav=2*((freq*t)%1)-1
        
        startIdx=int(self.sampleRate*start)
        self.wave[startIdx:startIdx+dur]+=wav*amp*10**(volume/self.maxVolume-1)
        
        
    def generateSine(self, note, start, duration, volume, easing: Envelope):
        dur=int(self.sampleRate * duration)
        freq=noteToFrequency(note)
        t = np.linspace(0, duration, dur, endpoint=False)
        wave = easing.generateAmplitude(dur)*10**(volume/self.maxVolume-1) * np.sin(2 * np.pi * freq * t)
        startIdx=int(self.sampleRate*start)
        self.wave[startIdx:startIdx+dur]+=wave
    
    def generateSquare(self, note, start, duration, volume, easing: Envelope):
        dur=int(self.sampleRate * duration)
        freq=noteToFrequency(note)
        t = np.linspace(0, duration, dur, endpoint=False)
        wave = easing.generateAmplitude(dur)*10**(volume/self.maxVolume-1) * np.array([1 if i>0 else -1 for i in np.sin(2 * np.pi * freq * t)]).astype(np.float32)
        startIdx=int(self.sampleRate*start)
        self.wave[startIdx:startIdx+dur]+=wave
    
    def generateTriangle(self, note, start, duration, volume, easing: Envelope):
        dur=int(self.sampleRate * duration)
        freq=noteToFrequency(note)
        t = np.linspace(0, duration, dur, endpoint=False)
        wave = easing.generateAmplitude(dur)*10**(volume/self.maxVolume-1) * np.array([4*(i%0.5)-1 if i%1<0.5 else 1-4*(i%0.5) for i in freq*t]).astype(np.float32)
        startIdx=int(self.sampleRate*start)
        self.wave[startIdx:startIdx+dur]+=wave
    
    def generateSawtooth(self, note, start, duration, volume, easing: Envelope):
        dur=int(self.sampleRate * duration)
        freq=noteToFrequency(note)
        t = np.linspace(0, duration, dur, endpoint=False)
        wave = easing.generateAmplitude(dur)*10**(volume/self.maxVolume-1) * np.array([2*(i%1)-1 for i in freq*t]).astype(np.float32)
        startIdx=int(self.sampleRate*start)
        self.wave[startIdx:startIdx+dur]+=wave
    

    def finishWave(self):
        print("Finishing up...")
        self.waveInt16 = np.int16(self.wave * 32767)
        #print(self.waveInt16)

    def save(self, title):
        with wavelib.open(f"{title}.wav", "w") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(self.sampleRate)
            f.writeframes(self.waveInt16.tobytes())
        print("File Saved!")
        #write(f"{title}.wav", self.sampleRate, self.waveInt16)
        
class BeepBox:
    def __init__(self, tempo:int=60, sampleRate:int=44100, startOffset:float=0.5, endOffset:float=1, debug=False):
        self.debug=debug
        if self.debug:
            self.initialized=time.time()
        self.wave=Wave(sampleRate=sampleRate, startOffset=startOffset, endOffset=endOffset)
        self.tempo=60
        self.sampleRate=sampleRate
        self.startOffset=startOffset
        self.endOffset=endOffset
        self.noteData=[]
        self.transpose=0
    
    def setTempo(self, tempo:int):
        self.tempo=tempo
    
    def transpose(self, transpose:int):
        self.transpose=transpose
        
    def addNote(self, note:int, beat:float, duration:float, type:str, volume:float, easing: Envelope):
        self.noteData.append({"note":note, "beat":beat, "type":type, "duration":duration, "volume":volume, "easing": easing})
        if self.debug:
            print(f"Added note(id={note}, type={type})")

    def generateWave(self, file):
        if self.debug:
            print("Initializing file generation...")
            self.start=time.time()
        self.wave.reset(self.sampleRate, self.startOffset, self.endOffset)
        tmst=60/self.tempo
        for i in self.noteData:
            self.wave.addNote(note=i["note"]+self.transpose, timestamp=tmst*i["beat"], type=i["type"], duration=tmst*i["duration"], volume=i["volume"], easing=i["easing"])
        self.wave.generateWave()
        self.wave.save(file)
        if self.debug:
            self.end=time.time()
            print(f"Wave file saved as {file}. Finished in {self.end-self.start} seconds.")
    
class Section:
    def __init__(self, debug=False):
        """A section object allows us to
        store notes here and paste them directly
        to beepbox instances."""
        self.noteData=[]
        self.debug=debug
    
    def addNote(self, note:int, beat:float, duration:float, type:str, volume:float, easing: Envelope):
        self.noteData.append({"note":note, "beat":beat, "type":type, "duration":duration, "volume":volume, "easing": easing})
        if self.debug:
            print(f"Added note(id={note}, type={type})")
 
    def pasteToSection(self, section: "Section", startingBeat):
        if self.debug:
            print(f"Copying {len(self.noteData)} notes to another Section")
        #section.noteData.extend(self.noteData)
        for i in self.noteData:
            section.addNote(note=i["note"], beat=i["beat"]+startingBeat, duration=i["duration"], type=i["type"], volume=i["volume"], easing=i["easing"])

    
    def pasteToBeepBox(self, beepbox:BeepBox, startingBeat):
        for i in self.noteData:
            beepbox.addNote(note=i["note"], beat=i["beat"]+startingBeat, duration=i["duration"], type=i["type"], volume=i["volume"], easing=i["easing"])
        if self.debug:
            print(f"Copying {len(self.noteData)} notes to BeepBox")

