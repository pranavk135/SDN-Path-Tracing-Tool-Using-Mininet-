from mininet.net import Mininet
from mininet.node import Controller, RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel
from mininet.link import TCLink

def create_topology():
    net = Mininet(controller=RemoteController,
                  switch=OVSSwitch,
                  link=TCLink)

    # Add Remote Controller (Ryu)
    c0 = net.addController('c0',
                           controller=RemoteController,
                           ip='127.0.0.1',
                           port=6633)

    # Add Switches with OpenFlow 1.3
    s1 = net.addSwitch('s1', protocols='OpenFlow13')
    s2 = net.addSwitch('s2', protocols='OpenFlow13')
    s3 = net.addSwitch('s3', protocols='OpenFlow13')
    s4 = net.addSwitch('s4', protocols='OpenFlow13')

    # Add Hosts
    h1 = net.addHost('h1', ip='10.0.0.1/24', mac='00:00:00:00:00:01')
    h2 = net.addHost('h2', ip='10.0.0.2/24', mac='00:00:00:00:00:02')
    h3 = net.addHost('h3', ip='10.0.0.3/24', mac='00:00:00:00:00:03')
    h4 = net.addHost('h4', ip='10.0.0.4/24', mac='00:00:00:00:00:04')

    # Add Links (switch-switch) - linear, no loop
    net.addLink(s1, s2, bw=10)
    net.addLink(s2, s3, bw=10)
    net.addLink(s3, s4, bw=10)

    # Add Links (host-switch)
    net.addLink(h1, s1)
    net.addLink(h2, s2)
    net.addLink(h3, s3)
    net.addLink(h4, s4)

    # Start network
    net.start()

    print("\n=== Topology Started ===")
    print("Hosts: h1(10.0.0.1), h2(10.0.0.2), h3(10.0.0.3), h4(10.0.0.4)")
    print("Switches: h1-s1-s2-s3-s4-h4 (linear)")
    print("Controller: Ryu at 127.0.0.1:6633")
    print("========================\n")
    print("Waiting for Ryu to learn topology...")
    import time
    time.sleep(5)

    # Test connectivity
    print("Testing connectivity...")
    net.pingAll()

    # Open Mininet CLI
    CLI(net)

    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    create_topology()
