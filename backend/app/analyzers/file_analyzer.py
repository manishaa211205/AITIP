import io, os, math, re
from app.core.utils import entropy, sha256_bytes, clamp

RISKY_EXT={'.exe','.dll','.scr','.bat','.cmd','.ps1','.js','.vbs','.jar','.msi','.apk'}
DOC_MACRO_EXT={'.docm','.xlsm','.pptm'}

class FileAnalyzer:
    def analyze(self,data:bytes,filename:str):
        ext=os.path.splitext(filename.lower())[1]
        ent=entropy(data[:5_000_000])
        sha=sha256_bytes(data)
        f={"size":len(data),"entropy":round(ent,3),"risky_extension":int(ext in RISKY_EXT),"macro_extension":int(ext in DOC_MACRO_EXT),"mz_header":int(data[:2]==b'MZ'),"pdf_header":int(data[:4]==b'%PDF')}
        reasons=[]; s=.04
        if f['risky_extension']: s+=.20; reasons.append({"feature":"extension","impact":"risk+","detail":f"Executable/script-like extension: {ext}"})
        if f['macro_extension']: s+=.20; reasons.append({"feature":"macro_extension","impact":"risk+","detail":"Macro-enabled Office extension"})
        if ent>7.2: s+=.16; reasons.append({"feature":"entropy","impact":"risk+","detail":"High byte entropy may indicate packing/compression"})
        pe={}
        if f['mz_header']:
            try:
                import pefile
                obj=pefile.PE(data=data,fast_load=True); obj.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
                imports=[]
                for entry in getattr(obj,'DIRECTORY_ENTRY_IMPORT',[])[:30]:
                    dll=(entry.dll or b'').decode(errors='ignore')
                    imports.append(dll)
                pe={"machine":hex(obj.FILE_HEADER.Machine),"sections":obj.FILE_HEADER.NumberOfSections,"imports":imports[:20]}
                if obj.FILE_HEADER.NumberOfSections>10: s+=.08; reasons.append({"feature":"pe_sections","impact":"risk+","detail":"Unusually large PE section count"})
            except Exception as e: pe={"parse":"PE detected but parser could not fully inspect it"}
        return {"score":round(clamp(s),4),"features":f,"reasons":reasons,"sha256":sha,"extension":ext,"pe":pe,"model_mode":"static-safe-analysis"}
