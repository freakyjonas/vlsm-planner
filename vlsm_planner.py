#!/usr/bin/env python3
"""
vlsm_planner.py

VLSM Subnet Planner
Author: freakyjonas
License: MIT
Description:
  Plan VLSM subnets for a given base network.
  Interactive input: base network, number of subnets, subnet name, and required hosts.
  Output: network address, CIDR, netmask, host range, broadcast, usable hosts.
"""

import ipaddress
import math

MAX_SUBNETS = 100

def hosts_to_prefix(hosts_required):
    """
    Calculate the smallest CIDR that supports at least hosts_required hosts.
    """
    if hosts_required <= 0:
        raise ValueError("hosts_required must be > 0")
    needed = hosts_required + 2  # include network and broadcast
    bits = math.ceil(math.log2(needed))
    prefix = 32 - bits
    if prefix < 0:
        raise ValueError("Host requirement too large for IPv4")
    return prefix

def allocate_vlsm(base_net, requests):
    base = ipaddress.ip_network(base_net)
    base_start = int(base.network_address)
    base_end = int(base.broadcast_address)

    if len(requests) > MAX_SUBNETS:
        raise ValueError(f"Maximum {MAX_SUBNETS} subnets allowed.")

    # Calculate minimal prefix and block size for each subnet
    work = []
    for name, hosts in requests:
        prefix = hosts_to_prefix(hosts)
        block_size = 2 ** (32 - prefix)
        usable = max(block_size - 2, 0)
        work.append({
            "name": name,
            "hosts_required": hosts,
            "prefix": prefix,
            "block_size": block_size,
            "usable": usable
        })

    # Sort descending by block size (largest first) for VLSM
    work.sort(key=lambda x: x["block_size"], reverse=True)

    allocations = []
    next_free = base_start

    for item in work:
        prefix = item["prefix"]
        block = item["block_size"]
        # Align next_free to block boundary
        aligned = (next_free + block - 1) // block * block
        net_start = aligned
        net_end = net_start + block - 1

        if net_end > base_end:
            item["allocated"] = False
            item["error"] = "Not enough space in base network"
            allocations.append(item)
            next_free = net_end + 1
            continue

        net = ipaddress.ip_network((ipaddress.IPv4Address(net_start), prefix), strict=False)
        if block >= 4:
            first_host = ipaddress.IPv4Address(net_start + 1)
            last_host = ipaddress.IPv4Address(net_end - 1)
        else:
            first_host = "-"
            last_host = "-"

        allocations.append({
            "name": item["name"],
            "hosts_required": item["hosts_required"],
            "allocated": True,
            "network": str(net.network_address),
            "prefix": prefix,
            "netmask": str(net.netmask),
            "broadcast": str(net.broadcast_address),
            "first_host": str(first_host),
            "last_host": str(last_host),
            "usable_hosts": item["usable"]
        })

        next_free = net_end + 1

    return {
        "base": str(base),
        "allocations": allocations,
        "base_start": str(base.network_address),
        "base_end": str(base.broadcast_address)
    }

def interactive_input():
    base_net = input("Base network (e.g., 172.16.0.0/16): ").strip()
    n = int(input(f"How many subnets do you want to create? (max {MAX_SUBNETS}): ").strip())
    if n < 1 or n > MAX_SUBNETS:
        raise ValueError("Invalid number of subnets")

    requests = []
    for i in range(n):
        name = input(f"[{i+1}/{n}] Subnet name: ").strip()
        hosts = int(input(f"[{i+1}/{n}] Required hosts: ").strip())
        requests.append((name, hosts))
    return base_net, requests

def print_allocations(result):
    print(f"\nBase network: {result['base']} (Range: {result['base_start']} - {result['base_end']})\n")
    print(f"{'Name':20} {'Network':18} {'CIDR':5} {'Netmask':15} {'First Host':15} {'Last Host':15} {'Broadcast':15} {'Usable'}")
    print("-" * 120)
    for a in result["allocations"]:
        if a.get("allocated"):
            print(f"{a['name'][:20]:20} {a['network']:18} /{a['prefix']:3} {a['netmask']:15} {a['first_host']:15} {a['last_host']:15} {a['broadcast']:15} {a['usable_hosts']:6}")
        else:
            print(f"{a['name'][:20]:20} {'-':18} {'-':5} {'-':15} {'-':15} {'-':15} {'-':15} ERROR: {a.get('error','unknown')}")

def main():
    print("=== VLSM Subnet Planner ===")
    base_net, requests = interactive_input()
    result = allocate_vlsm(base_net, requests)
    print_allocations(result)

if __name__ == "__main__":
    main()
