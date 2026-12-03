#include <algorithm>
#include <chrono>
#include <climits>
#include <functional>
#include <iostream>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
struct Region{string id, domain; int capacity, cost;};
struct Work{string id; int demand, replicas; vector<int> allowed;};
struct Edge{int a,b,limit;};
vector<string> fields(string s){vector<string> a; string v; stringstream x(s); while(getline(x,v,'\t'))a.push_back(v); return a;}
int number(const string&s,int lo,int hi){size_t n=0; int v=stoi(s,&n);if(n!=s.size()||v<lo||v>hi)throw runtime_error("range");return v;}
bool identifier(string s){if(s.empty()||s.size()>40)return false;for(char c:s)if(!isalnum((unsigned char)c)&&c!='_'&&c!='-')return false;return true;}
int main(){try{
 string line; if(!getline(cin,line))throw runtime_error("empty"); auto h=fields(line);if(h.size()!=5||h[0]!="RW1")throw runtime_error("header");int nr=number(h[1],1,8),nw=number(h[2],1,8),ne=number(h[3],0,28),budget=number(h[4],1,300000);
 vector<Region> r;set<string> ids;
 for(int i=0;i<nr;i++){if(!getline(cin,line))throw runtime_error("region missing");auto f=fields(line);if(f.size()!=5||f[0]!="R"||!identifier(f[1])||!identifier(f[2])||!ids.insert(f[1]).second)throw runtime_error("region");r.push_back({f[1],f[2],number(f[3],1,100000),number(f[4],0,1000000)});}
 vector<Work>w;ids.clear();
 for(int i=0;i<nw;i++){if(!getline(cin,line))throw runtime_error("workload missing");auto f=fields(line);if(f.size()!=6||f[0]!="W"||!identifier(f[1])||!ids.insert(f[1]).second)throw runtime_error("workload");Work a{f[1],number(f[2],1,100000),number(f[3],1,3),{}};int n=number(f[4],1,nr);stringstream ss(f[5]);string v;set<int> seen;while(getline(ss,v,',')){int j=number(v,0,nr-1);if(!seen.insert(j).second)throw runtime_error("duplicate region");a.allowed.push_back(j);}if((int)a.allowed.size()!=n)throw runtime_error("allowed count");sort(a.allowed.begin(),a.allowed.end());w.push_back(a);}
 vector<vector<int>> latency(nr,vector<int>(nr));
 for(int i=0;i<nr;i++){if(!getline(cin,line))throw runtime_error("latency missing");auto f=fields(line);if(f.size()!=size_t(nr+1)||f[0]!="L")throw runtime_error("latency row");for(int j=0;j<nr;j++)latency[i][j]=number(f[j+1],0,10000);}
 for(int i=0;i<nr;i++)for(int j=0;j<nr;j++)if((i==j&&latency[i][j]!=0)||latency[i][j]!=latency[j][i])throw runtime_error("latency symmetry");
 vector<Edge>edges;set<pair<int,int>> ep;
 for(int i=0;i<ne;i++){if(!getline(cin,line))throw runtime_error("dependency missing");auto f=fields(line);if(f.size()!=4||f[0]!="E")throw runtime_error("dependency");int a=number(f[1],0,nw-1),b=number(f[2],0,nw-1);if(a==b||!ep.insert(minmax(a,b)).second)throw runtime_error("duplicate dependency");edges.push_back({a,b,number(f[3],0,10000)});}
 if(getline(cin,line))throw runtime_error("trailing input");
 vector<vector<vector<int>>> choices(nw);vector<vector<long long>> costs(nw);long long lower[9]={0};
 for(int i=0;i<nw;i++){vector<int>pick;set<string>domains;function<void(int)>comb=[&](int pos){if((int)pick.size()==w[i].replicas){choices[i].push_back(pick);return;}for(int k=pos;k<(int)w[i].allowed.size();k++){int ri=w[i].allowed[k];if(r[ri].capacity<w[i].demand||domains.count(r[ri].domain))continue;domains.insert(r[ri].domain);pick.push_back(ri);comb(k+1);pick.pop_back();domains.erase(r[ri].domain);}};comb(0);sort(choices[i].begin(),choices[i].end(),[&](auto&a,auto&b){long long x=0,y=0;for(int j:a)x+=r[j].cost;for(int j:b)y+=r[j].cost;return x==y?a<b:x<y;});for(auto c:choices[i]){long long cost=0;for(int j:c)cost+=(long long)r[j].cost*w[i].demand;costs[i].push_back(cost);}}
 for(int i=nw-1;i>=0;i--)lower[i]=lower[i+1]+(costs[i].empty()?0:costs[i][0]);
 vector<int>used(nr);vector<vector<int>> current(nw),best;long long bestcost=LLONG_MAX,nodes=0;bool limited=false;auto start=chrono::steady_clock::now();
 function<void(int,long long)> dfs=[&](int depth,long long cost){if(limited)return;if(nodes>=budget||chrono::steady_clock::now()-start>chrono::seconds(2)){limited=true;return;}nodes++;if(cost+lower[depth]>=bestcost)return;if(depth==nw){best=current;bestcost=cost;return;}for(int k=0;k<(int)choices[depth].size();k++){auto c=choices[depth][k];bool ok=true;for(int ri:c)if(used[ri]+w[depth].demand>r[ri].capacity)ok=false;if(!ok)continue;current[depth]=c;for(auto e:edges){int other=e.a==depth?e.b:(e.b==depth?e.a:-1);if(other>=0&&other<depth)for(int a:c)for(int b:current[other])if(latency[a][b]>e.limit)ok=false;}if(!ok)continue;for(int ri:c)used[ri]+=w[depth].demand;dfs(depth+1,cost+costs[depth][k]);for(int ri:c)used[ri]-=w[depth].demand;if(limited)break;}};
 bool empty=false;for(auto c:choices)if(c.empty())empty=true;if(!empty)dfs(0,0);
 string status=best.empty()?(limited?"unknown_limit":"infeasible"):(limited?"feasible_limit":"optimal");
 cout<<"{\"status\":\""<<status<<"\",\"nodes\":"<<nodes<<",\"cost_cents\":";if(best.empty())cout<<"null";else cout<<bestcost;
 cout<<",\"lower_bound_cents\":"<<lower[0]<<",\"assignments\":[";for(int i=0;i<(int)best.size();i++){if(i)cout<<",";cout<<"{\"workload\":\""<<w[i].id<<"\",\"regions\":[";for(int j=0;j<(int)best[i].size();j++){if(j)cout<<",";cout<<"\""<<r[best[i][j]].id<<"\"";}cout<<"]}";}cout<<"],\"local_gaps\":[";bool comma=false;for(int i=0;i<nw;i++)if(choices[i].empty()){if(comma)cout<<",";comma=true;cout<<"\""<<w[i].id<<" has no allowed replica combination with distinct fault domains and sufficient individual capacity\"";}cout<<"],\"elapsed_ms\":"<<chrono::duration_cast<chrono::milliseconds>(chrono::steady_clock::now()-start).count()<<"}";
 }catch(const exception&e){cerr<<"Invalid solver input: "<<e.what()<<"\n";return 2;}}
