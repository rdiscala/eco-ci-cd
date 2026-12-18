#!/usr/bin/env python3
"""Adapt the build-scoped upstream DPDK suite for the one-node SNO."""

import argparse
from pathlib import Path


OLD_ROLE = """\tmachineConfigPoolName = os.Getenv("ROLE_WORKER_CNF")
\tif machineConfigPoolName == "" {
\t\tmachineConfigPoolName = "worker-cnf"
\t}
\tworkerCnfLabelSelector = fmt.Sprintf("%s/%s=", utils.LabelRole, machineConfigPoolName)"""
NEW_ROLE = """\tworkerCnfRoleName := os.Getenv("ROLE_WORKER_CNF")
\tif workerCnfRoleName == "" {
\t\tworkerCnfRoleName = "worker-cnf"
\t}
\tmachineConfigPoolName = os.Getenv("CNF_TEST_MCP_NAME")
\tif machineConfigPoolName == "" {
\t\tmachineConfigPoolName = workerCnfRoleName
\t}
\tworkerCnfLabelSelector = fmt.Sprintf("%s/%s=", utils.LabelRole, workerCnfRoleName)"""
OLD_SETUP = """func findSriovDeviceForDPDK(sriovInfos *sriovcluster.EnabledNodes, nodeNames []string, vendorID, deviceID string) (string, *sriovv1.InterfaceExt, bool) {
\tfor _, nodeName := range nodeNames {"""
NEW_SETUP = """func findSriovDeviceForDPDK(sriovInfos *sriovcluster.EnabledNodes, nodeNames []string, vendorID, deviceID string) (string, *sriovv1.InterfaceExt, bool) {
\tallowedInterfaceFilter := os.Getenv("CNF_TEST_SRIOV_INTERFACES")
\tallowedInterfaces := map[string]struct{}{}
\tfor _, name := range strings.Split(allowedInterfaceFilter, ",") {
\t\tif name = strings.TrimSpace(name); name != "" {
\t\t\tallowedInterfaces[name] = struct{}{}
\t\t}
\t}
\tfor _, nodeName := range nodeNames {"""
OLD_FILTER = """\t\tfor _, iface := range nodeState.Status.Interfaces {
\t\t\tif iface.DeviceID == deviceID && iface.Vendor == vendorID {"""
NEW_FILTER = """\t\tfor _, iface := range nodeState.Status.Interfaces {
\t\t\tif allowedInterfaceFilter != "" {
\t\t\t\tif _, allowed := allowedInterfaces[iface.Name]; !allowed {
\t\t\t\t\tcontinue
\t\t\t\t}
\t\t\t}
\t\t\tif iface.DeviceID == deviceID && iface.Vendor == vendorID {"""


def adapt(path: Path) -> None:
    source = path.read_text()
    for old, new in ((OLD_ROLE, NEW_ROLE), (OLD_SETUP, NEW_SETUP), (OLD_FILTER, NEW_FILTER)):
        if new in source:
            continue
        if source.count(old) != 1:
            raise ValueError(f"{path}: upstream DPDK source changed; refusing an unverified patch")
        source = source.replace(old, new, 1)
    path.write_text(source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    adapt(parser.parse_args().source)
