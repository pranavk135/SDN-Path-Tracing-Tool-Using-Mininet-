"""
SDN Path Tracing Tool - Custom Ryu Controller
Handles: packet_in events, MAC learning, flow rule installation, firewall blocking
"""

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ether_types
from ryu.app.wsgi import ControllerBase, WSGIApplication, route
from ryu.lib import dpid as dpid_lib
import json

# ── Firewall: block traffic between these MAC pairs ──────────────────────────
BLOCKED_PAIRS = [
    ("00:00:00:00:00:01", "00:00:00:00:00:04"),  # h1 <-> h4 blocked
    ("00:00:00:00:00:04", "00:00:00:00:00:01"),
]

sdn_controller_instance = {}

class SDNPathController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]
    _CONTEXTS = {'wsgi': WSGIApplication}

    def __init__(self, *args, **kwargs):
        super(SDNPathController, self).__init__(*args, **kwargs)
        # mac_to_port[dpid][mac] = port
        self.mac_to_port = {}
        self.packet_in_count = 0
        wsgi = kwargs['wsgi']
        wsgi.register(SDNRestAPI, {'controller': self})
        sdn_controller_instance['app'] = self
        self.logger.info("=== SDN Path Tracer Controller Started ===")

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        """Called when a switch connects. Installs table-miss flow."""
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Table-miss: send all unmatched packets to controller
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, priority=0, match=match, actions=actions)
        self.logger.info("Switch %s connected. Table-miss flow installed.", datapath.id)

    def add_flow(self, datapath, priority, match, actions,
                 idle_timeout=0, hard_timeout=0):
        """Helper to install a flow rule into a switch."""
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        inst = [parser.OFPInstructionActions(
            ofproto.OFPIT_APPLY_ACTIONS, actions)]

        mod = parser.OFPFlowMod(
            datapath=datapath,
            priority=priority,
            idle_timeout=idle_timeout,
            hard_timeout=hard_timeout,
            match=match,
            instructions=inst
        )
        datapath.send_msg(mod)

    def add_block_flow(self, datapath, src_mac, dst_mac):
        """Install a DROP rule for blocked pairs."""
        parser = datapath.ofproto_parser
        match = parser.OFPMatch(eth_src=src_mac, eth_dst=dst_mac)
        # Empty actions = DROP
        self.add_flow(datapath, priority=10, match=match, actions=[])
        self.logger.info("FIREWALL: Blocked %s -> %s on switch %s",
                         src_mac, dst_mac, datapath.id)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        """
        Core packet_in handler:
        1. Parse incoming packet
        2. Check firewall rules
        3. Learn MAC -> port mapping
        4. Install flow rule or flood
        """
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        # Parse packet
        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]

        # Ignore LLDP
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        src = eth.src
        dst = eth.dst
        dpid = datapath.id
        self.packet_in_count += 1

        self.logger.info("packet_in dpid=%s src=%s dst=%s in_port=%s",
                         dpid, src, dst, in_port)

        # ── Firewall check ────────────────────────────────────────────────────
        if (src, dst) in BLOCKED_PAIRS:
            self.logger.info("FIREWALL DROP: %s -> %s", src, dst)
            self.add_block_flow(datapath, src, dst)
            return  # Drop packet, don't forward

        # ── MAC Learning ──────────────────────────────────────────────────────
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        # ── Forwarding decision ───────────────────────────────────────────────
        if dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][dst]
        else:
            out_port = ofproto.OFPP_FLOOD  # Unknown dst → flood

        actions = [parser.OFPActionOutput(out_port)]

        # Install flow rule if dst is known (avoid flooding next time)
        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_src=src, eth_dst=dst)
            self.add_flow(datapath,
                          priority=1,
                          match=match,
                          actions=actions,
                          idle_timeout=0,
                          hard_timeout=0)
            self.logger.info("Flow installed: dpid=%s %s->%s port=%s",
                             dpid, src, dst, out_port)

        # Send packet out
        data = None
        if msg.buffer_id == ofproto.OFP_NO_BUFFER:
            data = msg.data

        out = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=msg.buffer_id,
            in_port=in_port,
            actions=actions,
            data=data
        )
        datapath.send_msg(out)


# ── REST API ──────────────────────────────────────────────────────────────────
class SDNRestAPI(ControllerBase):
    def __init__(self, req, link, data, **config):
        super(SDNRestAPI, self).__init__(req, link, data, **config)
        self.controller = data['controller']

    @route('sdn', '/sdn/mac_table', methods=['GET'])
    def get_mac_table(self, req, **kwargs):
        app = self.controller
        return json.dumps(app.mac_to_port)

    @route('sdn', '/sdn/packet_count', methods=['GET'])
    def get_packet_count(self, req, **kwargs):
        app = self.controller
        return json.dumps({'packet_in_count': app.packet_in_count})

    @route('sdn', '/sdn/blocked_pairs', methods=['GET'])
    def get_blocked(self, req, **kwargs):
        return json.dumps({'blocked': BLOCKED_PAIRS})
