#include "stdafx.h"
#include "Emubase.h"
#include "Board.h"
const TCHAR* REGISTER_NAME[]={"R0","R1","R2","R3","R4","R5","SP","PC"};
void PrintOctalValue(char* buf,WORD n){sprintf(buf,"%06o",n);}
void DebugPrint(LPCTSTR){}
void DebugPrintFormat(LPCTSTR,...){}
void DebugLog(LPCTSTR){}
void DebugLogFormat(LPCTSTR,...){}
void AlertWarning(LPCTSTR s){fprintf(stderr,"%s\n",s);}
void AlertWarningFormat(LPCTSTR,...){}
CMotherboard* g_pBoard;
bool g_okEmulatorInitialized=true;
#include "screen.inc"
static uint8_t img[UKNCIMAGE_SIZE], sound[10000000];
static int samples;
void CALLBACK audio(unsigned short l,unsigned short){if(samples<sizeof sound)sound[samples++]=l>>7;}
void save(const char* name,void* p,size_t n){
 FILE* f=fopen(name,"wb"); if(!f || fwrite(p,1,n,f)!=n)exit(3);fclose(f);
}
#ifdef FRAME_CLOCK
CProcessor* clockedPPU=nullptr;
unsigned long long ppuTime=0;
unsigned char watchedPC[65536];
static int sensors[32],sensorCount;
static FILE* traceFile;
void samplePC(unsigned pc){
 fprintf(traceFile,"%llu %u",ppuTime,pc);
 for(int j=0;j<sensorCount;++j)fprintf(traceFile," %u",g_pBoard->GetRAMWord(0,sensors[j]));
 fprintf(traceFile," %u\n",MAKEWORD(g_pBoard->GetRAMByte(1,352),g_pBoard->GetRAMByte(2,352)));
}
#endif
int main(int argc,char** argv){
 if(argc<3)return 1;
 FILE *f=fopen(argv[2],"rb");if(!f)return 2;
 int size=fread(img,1,sizeof(img),f);fclose(f);
 if(!strcmp(argv[1],"dis")){
  for(int x=strtol(argv[3],0,0);x<strtol(argv[4],0,0);){
    char ins[64],arg[128];
    int n=DisassembleInstruction((WORD*)(img+x),x,ins,arg);
    printf("%06o %06o %s %s\n",x,*(WORD*)(img+x),ins,arg);
    x+=n*2;
  }
  return 0;
 }
 CProcessor::Init();
 CMotherboard mb; g_pBoard=&mb;
 mb.Reset();
 if(size==32768)mb.LoadROM(img);
 else if(size==UKNCIMAGE_SIZE)mb.LoadFromImage(img);
 else return 4;
 if(strcmp(argv[1],"-")&&!mb.AttachFloppyImage(0,argv[1]))return 5;
#ifdef FRAME_CLOCK
 if(argc!=5)return 10;
 FILE* config=fopen(argv[3],"r");
 traceFile=fopen(argv[4],"w");
 if(!config || !traceFile)return 11;
 int n;
 while(fscanf(config,"%d",&n)==1 && n>=0){
  if(n>65535)return 12;
  watchedPC[n]=1;
 }
 while(fscanf(config,"%d",&n)==1){
  if(n<0 || n>=65535 || sensorCount>=32)return 13;
  sensors[sensorCount++]=n;
 }
 fclose(config);
 clockedPPU=mb.GetPPU();
#endif
 mb.SetSoundGenCallback(audio);
 char op[8],file[260];
 int frame=0,a,b,c;
 const DWORD* colors=ScreenView_StandardGRBColors;
 while(scanf("%7s",op)==1){
   switch(*op){
   case 'b': { // Stop before rendering, when all platform slots are consistent.
    if(scanf("%i",&a)!=1)return 6;
    uint16_t bps[]={static_cast<uint16_t>(a),0177777};
    if(mb.GetPPU()->GetPC()==a)mb.DebugTicks();
    mb.SetPPUBreakpoints(bps);
    for(int count=0;mb.SystemFrame();count++)if(count>=5)return 7;
    mb.SetPPUBreakpoints(nullptr);
    break;
   }
   case 'f':scanf("%d",&a);while(a-->0){mb.SystemFrame();frame++;}break;
   case 'k':scanf("%i%d",&a,&b);mb.KeyboardEvent(a,b!=0);break;
   case 'd':scanf("%s",file);mb.SaveToImage(img);
    ((DWORD*)img)[0]=UKNCIMAGE_HEADER1;((DWORD*)img)[1]=UKNCIMAGE_HEADER2;
    ((DWORD*)img)[2]=UKNCIMAGE_VERSION;((DWORD*)img)[3]=UKNCIMAGE_SIZE;
    save(file,img,sizeof(img));break;
   case 'c':
    if(scanf("%i",&a)!=1 || (a!=1 && a!=3))return 8;
    colors=a==1?ScreenView_StandardRGBColors:ScreenView_StandardGRBColors;
    break;
   case 's':{scanf("%s",file);static DWORD data[640*288];
     Emulator_PrepareScreenRGB32(data,colors);
     save(file,data,sizeof(data));break;}
   case 'a':scanf("%s",file);save(file,sound,samples);samples=0;break;
   case 'r':scanf("%i%i%i",&a,&b,&c);
     for(int i=0;i<c;i++,b+=2)printf("%u ",a==3?MAKEWORD(mb.GetRAMByte(1,b/2),mb.GetRAMByte(2,b/2)):mb.GetRAMWord(a,b));
     puts("");break;
   case 'p':printf("%d ",frame);for(CProcessor* pr:{mb.GetCPU(),mb.GetPPU()}){
      printf("%06o PS%06o ",pr->GetPC(),pr->GetPSW());for(int j=0;j<7;j++)printf("%06o ",pr->GetReg(j));
    }puts("");break;
   }
   fflush(stdout);
 }
}
