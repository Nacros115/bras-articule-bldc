// Petit autorouteur a grille (0,1 mm, 2 faces) avec negociation : route, repere les conflits, arrache et recommence.
#include <bits/stdc++.h>
using namespace std;
const int N=425; const double G=0.1, O=-21.2, CL=0.16, VR=0.3, EDGE=0.45;
struct Pad{int net,mask;double x,y,w,h;bool th;}; struct Net{string n;double w;bool plane;};
struct Seg{double x0,y0,x1,y1;int l;double w;bool via;};
vector<Net> nets; vector<Pad> pads; vector<vector<Seg>> R; vector<array<double,3>> holes; vector<array<double,2>> fixv; int gnd=0;
static float hT[2][N*N],hV[N*N],sT[2][N*N],sV[N*N],hist_[2][N*N];
inline int ix(double v){return (int)lround((v-O)/G);} inline double cd(int i){return O+i*G;}
template<class F> void rect(double x,double y,double w,double h,double r,F f){for(int j=max(0,ix(y-h-r));j<=min(N-1,ix(y+h+r));j++)for(int i=max(0,ix(x-w-r));i<=min(N-1,ix(x+w+r));i++){double dx=max(0.,fabs(cd(i)-x)-w),dy=max(0.,fabs(cd(j)-y)-h);if(dx*dx+dy*dy<r*r-1e-9)f(j*N+i);}}
template<class F> void cap(const Seg&s,double r,F f){for(int j=max(0,ix(min(s.y0,s.y1)-r));j<=min(N-1,ix(max(s.y0,s.y1)+r));j++)for(int i=max(0,ix(min(s.x0,s.x1)-r));i<=min(N-1,ix(max(s.x0,s.x1)+r));i++){double px=cd(i),py=cd(j),vx=s.x1-s.x0,vy=s.y1-s.y0,L=vx*vx+vy*vy,t=L>0?((px-s.x0)*vx+(py-s.y0)*vy)/L:0;t=min(1.,max(0.,t));double dx=px-s.x0-t*vx,dy=py-s.y0-t*vy;if(dx*dx+dy*dy<r*r-1e-9)f(j*N+i);}}
void grids(int n){double hw=nets[n].w/2;memset(hT,0,sizeof hT);memset(hV,0,sizeof hV);memset(sT,0,sizeof sT);memset(sV,0,sizeof sV);
 for(int j=0;j<N;j++)for(int i=0;i<N;i++){double m=21.15-max(fabs(cd(i)),fabs(cd(j)));double cx=max(0.,fabs(cd(i))-18.15),cy=max(0.,fabs(cd(j))-18.15);if(cx>0&&cy>0)m=3-hypot(cx,cy);if(m<EDGE+hw)hT[0][j*N+i]=hT[1][j*N+i]=1;if(m<EDGE+VR)hV[j*N+i]=1;}
 for(auto&h:holes){Seg s{h[0],h[1],h[0],h[1],0,0,0};cap(s,h[2]+0.3+hw,[&](int k){hT[0][k]=hT[1][k]=1;});cap(s,h[2]+0.3+VR,[&](int k){hV[k]=1;});}
 for(auto&p:pads){for(int l=0;l<2;l++)if(p.mask>>l&1&&p.net!=n)rect(p.x,p.y,p.w,p.h,CL+hw,[&](int k){hT[l][k]=1;});rect(p.x,p.y,p.w,p.h,p.net!=n?CL+VR:(p.th?0.0:VR+0.03),[&](int k){hV[k]=1;});}
 for(auto&v:fixv){Seg s{v[0],v[1],v[0],v[1],0,0,0};if(n!=gnd)cap(s,0.25+CL+hw,[&](int k){hT[0][k]=hT[1][k]=1;});cap(s,0.25+CL+VR,[&](int k){hV[k]=1;});}
 for(int m=0;m<(int)nets.size();m++)if(m!=n)for(auto&s:R[m]){double r=s.w/2+CL;for(int l=0;l<2;l++)if(s.via||s.l==l)cap(s,r+hw,[&](int k){sT[l][k]+=1;});cap(s,r+VR,[&](int k){sV[k]+=1;});}
}
bool conflict(const Seg&a,const Seg&b){if(!a.via&&!b.via&&a.l!=b.l)return false;double L=max(hypot(a.x1-a.x0,a.y1-a.y0),0.0),need=a.w/2+b.w/2+CL-1e-6;int K=max(1,(int)(L/0.05));for(int i=0;i<=K;i++){double x=a.x0+(a.x1-a.x0)*i/K,y=a.y0+(a.y1-a.y0)*i/K,vx=b.x1-b.x0,vy=b.y1-b.y0,q=vx*vx+vy*vy,t=q>0?((x-b.x0)*vx+(y-b.y0)*vy)/q:0;t=min(1.,max(0.,t));if(hypot(x-b.x0-t*vx,y-b.y0-t*vy)<need)return true;}return false;}
static float D[2*N*N];static int P[2*N*N];
bool route(int n,double pen){R[n].clear();grids(n);vector<int> my;for(int i=0;i<(int)pads.size();i++)if(pads[i].net==n)my.push_back(i);if(my.empty())return true;double w=nets[n].w;
 auto cells=[&](int pi,auto f){auto&p=pads[pi];for(int l=0;l<2;l++)if(p.mask>>l&1){bool any=false;rect(p.x,p.y,p.th?min(p.w,p.h)*0.35:max(0.,p.w-w/2),p.th?min(p.w,p.h)*0.35:max(0.,p.h-w/2),0.051,[&](int k){if(!hT[l][k]){f(l*N*N+k);any=true;}});if(!any)f(l*N*N+ix(p.y)*N+ix(p.x));}};
 vector<char> goal(2*N*N),src(2*N*N);bool plane=nets[n].plane;
 vector<int> todo;vector<int> srcs;if(plane){for(int i:my)if(!pads[i].th)todo.push_back(i);}else{cells(my[0],[&](int s){srcs.push_back(s);});todo.assign(my.begin()+1,my.end());}
 bool ok=true;while(!todo.empty()){fill(goal.begin(),goal.end(),0);if(plane){srcs.clear();cells(todo[0],[&](int s){srcs.push_back(s);});}else for(int t:todo)cells(t,[&](int s){goal[s]=1;});
  fill(D,D+2*N*N,1e9f);typedef pair<float,int> Q;priority_queue<Q,vector<Q>,greater<Q>> q;for(int s:srcs){D[s]=0;P[s]=-1;q.push({0,s});}
  vector<char> own(N*N);if(plane){for(auto&s:R[n])if(s.via){cap(s,0.62,[&](int k){hV[k]=1;});own[ix(s.y0)*N+ix(s.x0)]=1;}for(auto&v:fixv)if(n==gnd){Seg s{v[0],v[1],v[0],v[1],0,0,0};cap(s,0.6,[&](int k){hV[k]=1;});}}
  int end=-1,endvia=0;static const int dx[8]={1,-1,0,0,1,1,-1,-1},dy[8]={0,0,1,-1,1,-1,1,-1};
  while(!q.empty()){auto[d,s]=q.top();q.pop();if(d>D[s])continue;if(s>=0x3fffffff)break;int l=s/(N*N),k=s%(N*N),x=k%N,y=k/N;
   if(goal[s]){end=s;break;}
   if(plane&&own[k]){end=s;break;}
   if(plane&&!hV[k]&&sV[k]*pen<0.5&&d>0){end=s;endvia=1;break;}
   for(int a=0;a<8;a++){int X=x+dx[a],Y=y+dy[a];if(X<0||Y<0||X>=N||Y>=N)continue;int K=Y*N+X,t=l*N*N+K;if(hT[l][K]&&!goal[t])continue;float c=(a<4?1.f:1.414f)*(1+hist_[l][K])+(sT[l][K]>0?pen*sT[l][K]:0);if(d+c<D[t]){D[t]=d+c;P[t]=s;q.push({d+c,t});}}
   if(!hV[k]&&!plane){int t=(1-l)*N*N+k;float c=12+(sV[k]>0?pen*8*sV[k]:0);if(!hT[1-l][k]&&d+c<D[t]){D[t]=d+c;P[t]=s;q.push({d+c,t});}}}
  if(end<0){ok=false;if(plane){todo.erase(todo.begin());continue;}break;}
  vector<int> path;for(int s=end;s>=0;s=P[s])path.push_back(s);
  if(endvia){int k=end%(N*N);R[n].push_back({cd(k%N),cd(k/N),cd(k%N),cd(k/N),0,2*VR,true});}
  for(size_t i=0;i+1<path.size();){int a=path[i],b=path[i+1];int la=a/(N*N),lb=b/(N*N),ka=a%(N*N),kb=b%(N*N);if(la!=lb){R[n].push_back({cd(ka%N),cd(ka/N),cd(ka%N),cd(ka/N),0,2*VR,true});i++;continue;}int ddx=kb%N-ka%N,ddy=kb/N-ka/N;size_t j=i+1;while(j+1<path.size()){int c=path[j],e=path[j+1];if(c/(N*N)!=la||e/(N*N)!=la)break;int u=e%(N*N),v=c%(N*N);if(u%N-v%N!=ddx||u/N-v/N!=ddy)break;j++;}int e=path[j]%(N*N);R[n].push_back({cd(ka%N),cd(ka/N),cd(e%N),cd(e/N),la,w,false});i=j;}
  if(plane)todo.erase(todo.begin());else{for(int s:path)srcs.push_back(s);for(size_t i=0;i<todo.size();){bool hit=false;cells(todo[i],[&](int s){if(s==end)hit=true;});if(hit){cells(todo[i],[&](int s){srcs.push_back(s);});todo.erase(todo.begin()+i);}else i++;}}
 }return ok;}
int main(int ac,char**av){int SEED=ac>1?atoi(av[1]):1;string t;while(cin>>t){if(t=="net"){Net n;int p;cin>>n.n>>n.w>>p;n.plane=p;if(n.n=="GND")gnd=nets.size();nets.push_back(n);}else if(t=="pad"){Pad p;int th;cin>>p.net>>p.mask>>p.x>>p.y>>p.w>>p.h>>th;p.th=th;pads.push_back(p);}else if(t=="hole"){double a,b,c;cin>>a>>b>>c;holes.push_back({a,b,c});}else if(t=="via"){double a,b;cin>>a>>b;fixv.push_back({a,b});}}
 int M=nets.size();R.resize(M);vector<double> len(M);vector<int> cnt(M);for(int n=0;n<M;n++){double a=1e9,b=-1e9,c=1e9,d=-1e9;for(auto&p:pads)if(p.net==n){cnt[n]++;a=min(a,p.x);b=max(b,p.x);c=min(c,p.y);d=max(d,p.y);}len[n]=nets[n].plane?1000:b-a+d-c;}
 vector<int> ord(M);iota(ord.begin(),ord.end(),0);sort(ord.begin(),ord.end(),[&](int a,int b){return len[a]<len[b];});set<int> todo(ord.begin(),ord.end());double pen=2;int best=1e9;vector<vector<Seg>> B;
 for(int it=0;it<400;it++){int fail=0;for(int n:ord)if(todo.count(n))if(!route(n,pen))fail++,cerr<<"echec "<<nets[n].n<<"\n";
  set<int> bad;int nc=0;for(int a=0;a<M;a++)for(int b=a+1;b<M;b++){bool c=false;for(auto&s:R[a]){for(auto&u:R[b])if(conflict(s,u)){c=true;for(int l=0;l<2;l++)if(s.via||s.l==l)cap(u.via||1?u:u,0.15,[&](int k){if(u.via||u.l==l)hist_[l][k]+=0.35;});}}if(c){nc++;bad.insert(a);bad.insert(b);}}
  if(nc+100*fail<best){best=nc+100*fail;B=R;}if(it%10==0||nc==0)cerr<<it<<" conflits "<<nc<<" echecs "<<fail<<"\n";if(nc==0&&fail==0)break;pen=min(60.,pen*1.12);todo=bad;for(int n:ord)if(cnt[n]>1&&R[n].empty())todo.insert(n);static mt19937 g(SEED);shuffle(ord.begin(),ord.end(),g);if(it%60==59){pen=3;memset(hist_,0,sizeof hist_);for(int n:vector<int>(todo.begin(),todo.end()))for(int m=0;m<M;m++)if(g()%6==0)todo.insert(m);}}
 R=B;cerr<<"reste "<<best<<"\n";for(int n=0;n<M;n++)for(auto&s:R[n])printf("%s %d %.3f %.3f %.3f %.3f %d %.3f\n",nets[n].n.c_str(),(int)s.via,s.x0,s.y0,s.x1,s.y1,s.l,s.w);return best?1:0;}
