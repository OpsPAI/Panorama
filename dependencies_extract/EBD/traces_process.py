import json

class Span:
    def __init__(self, service, start, end):
        self.service = service
        self.start = start
        self.end = end

class TraceProcessor:
    def __init__(self):
        self.allSpans = {}
        self.span_children = {}
        self.root = None
        self.traces = {}

    def empty(self):
        self.allSpans = {}
        self.span_children = {}
        self.root = None

    def get_processes(self, trace):
        processes = {}
        for process in trace.get("processes").keys():
            processes[process] = trace.get("processes")[process].get("serviceName")
        return processes

    def process_spans(self, trace, processes):
        self.empty()
        find_root = False
        for span in trace.get("spans"):
            span_id = span.get("spanID")
            startTime = span.get("startTime")
            duration = span.get("duration")
            if len(span.get("references")) == 0:
                if find_root:
                    print("another root!")
                    raise
                find_root = True
                self.root = span_id
            else:
                parent = span.get("references")[0].get("spanID")
                if parent in self.span_children.keys():
                    self.span_children[parent].append(span_id)
                else:
                    self.span_children[parent] = [span_id]
            service = processes[span.get("processID")]

            self.allSpans[span_id] = Span(service, startTime, startTime + duration)

    def process_trace(self, trace):
        processes = self.get_processes(trace)
        self.process_spans(trace, processes)

    def process_traces(self, traces):
        tracesID = []
        for trace in traces:
            traceID = trace.get("traceID")
            if traceID in tracesID:
                continue
            tracesID.append(traceID)
            self.process_trace(trace)
        print("trace amount:", len(tracesID))


    def save_traces(self, traces, api):
        tracesID = []
        deduplicated_traces = []
        for trace in traces:
            traceID = trace.get("traceID")
            if traceID in tracesID:
                continue
            tracesID.append(traceID)
            deduplicated_traces.append(trace)
        self.traces.setdefault(api, []).append(deduplicated_traces)
        # with open("../result/TrainTicket/test.json", "w") as f:
        #     json.dump({"data": deduplicated_traces}, f)

    def get_spans(self):
        return self.allSpans
    def get_spanChildren(self):
        return self.span_children
    def get_root(self):
        return self.root

