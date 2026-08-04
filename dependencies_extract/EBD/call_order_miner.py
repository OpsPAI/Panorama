class Node:
    def __init__(self, start, end, service):
        self.start = start
        self.end = end
        self.service = service


class DependencyMiner:
    def __init__(self, traceProcessor):
        self.sequential_dependency = {}
        self.traceProcessor = traceProcessor
        self.delta = 0

    def mine_sequential(self, spans, span_children, root):
        root_span = spans[root]
        root_service = root_span.service
        if not root_service in self.sequential_dependency.keys():
            self.sequential_dependency[root_service] = {}

        callee_nodes = []
        if not root in span_children.keys():
            return
        for callee in span_children[root]:
            child_span = spans[callee]
            start = child_span.start
            end = child_span.end
            if callee not in span_children.keys():
                continue
            if len(span_children[callee]) != 1:
                print("send one request to more than one service?", callee)
                raise
            
            self.mine_sequential(spans, span_children, span_children[callee][0])

            service = spans[span_children[callee][0]].service
            callee_nodes.append(Node(start, end, service))

        sorted_callee_nodes = sorted(callee_nodes, key=lambda node: node.start)
        
        n = len(sorted_callee_nodes)
        for i in range(n - 1):
            node_i = sorted_callee_nodes[i]
            node_j = sorted_callee_nodes[i + 1]
            if node_j.start + self.delta > node_i.end:
                service_i = node_i.service
                service_j = node_j.service
                self.sequential_dependency[root_service].setdefault(service_i, set()).add(service_j)
    
    def mine_sequential_social(self, spans, span_children, root):
        for span_id in span_children.keys():
            if span_id not in spans.keys():
                continue
            span = spans[span_id]
            self.sequential_dependency.setdefault(span.service, {})
            children = span_children[span_id]
            if len(children) <= 1:
                continue
            callee_nodes = []
            for child in children:
                child_span = spans[child]
                start = child_span.start
                end = child_span.end
                callee_nodes.append(Node(start, end, child_span.service))
            sorted_callee_nodes = sorted(callee_nodes, key=lambda node: node.start)
            n = len(sorted_callee_nodes)
            for i in range(n - 1):
                node_i = sorted_callee_nodes[i]
                node_j = sorted_callee_nodes[i + 1]
                if node_j.start > node_i.end:
                    service_i = node_i.service
                    service_j = node_j.service
                    self.sequential_dependency[span.service].setdefault(service_i, set()).add(service_j)

    def get_sequential_dependency(self, spans, span_children, root):
        self.mine_sequential_social(spans, span_children, root)
        return self.sequential_dependency

    def mine_sequential_dependency(self, url, allTraces, Gateway):
        self.traceProcessor.save_traces(allTraces, url)
        self.traceProcessor.process_traces(allTraces)
        spans = self.traceProcessor.get_spans()
        span_children = self.traceProcessor.get_spanChildren()
        root = self.traceProcessor.get_root()
        
        if Gateway:
            if len(span_children[root]) != 1:
                print("Gateway forward to more than one service?")
                raise
            root = span_children[root][0]
        
        sequential_dependency = self.get_sequential_dependency(spans, span_children, root)
        
    def result(self):

        for root_service in self.sequential_dependency.keys():
            for service in self.sequential_dependency[root_service].keys():
                self.sequential_dependency[root_service][service] = list(self.sequential_dependency[root_service][service])
        return self.sequential_dependency
