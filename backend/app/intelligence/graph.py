from pathlib import Path
import json, networkx as nx
from app.config import settings
from app.core.utils import clamp

class ThreatGraph:
    def __init__(self):
        self.path=Path(settings.AITIP_GRAPH_PATH); self.g=nx.Graph(); self._load()
    def _load(self):
        if self.path.exists():
            try: self.g=nx.node_link_graph(json.loads(self.path.read_text()), edges="links")
            except Exception: self.g=nx.Graph()
    def save(self):
        self.path.write_text(json.dumps(nx.node_link_data(self.g, edges="links"),indent=2))
    def add_artifact(self,artifact_id,indicators,risk):
        self.g.add_node(artifact_id,kind='artifact',risk=float(risk))
        for kind,val in indicators.items():
            if not val or isinstance(val,(dict,list)): continue
            node=f"{kind}:{str(val).lower()}"; self.g.add_node(node,kind=kind); self.g.add_edge(artifact_id,node)
        self.save()
    def verify_artifact(self,artifact_id,label):
        """Only analyst-verified labels are eligible to influence graph context."""
        if artifact_id not in self.g: return False
        value=1.0 if label=='malicious' else (0.55 if label=='suspicious' else 0.0)
        self.g.nodes[artifact_id]['verified_risk']=value
        self.g.nodes[artifact_id]['verified_label']=label
        self.save(); return True
    def score(self,indicators):
        scores=[]; evidence=[]
        for kind,val in indicators.items():
            if not val or isinstance(val,(dict,list)): continue
            node=f"{kind}:{str(val).lower()}"
            if node in self.g:
                neigh=list(self.g.neighbors(node)); risks=[self.g.nodes[n]['verified_risk'] for n in neigh if self.g.nodes[n].get('kind')=='artifact' and 'verified_risk' in self.g.nodes[n]]
                if risks:
                    s=sum(risks)/len(risks); scores.append(s); evidence.append({"node":node,"related_artifacts":len(risks),"mean_related_risk":round(s,4)})
        return {"score":round(clamp(max(scores) if scores else 0),4),"evidence":evidence}
    def summary(self):
        return {"nodes":self.g.number_of_nodes(),"edges":self.g.number_of_edges()}
