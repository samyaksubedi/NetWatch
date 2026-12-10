"""Low-level network adapters.

This package is the *only* place that touches Scapy / raw NIC access. Everything
above it (services, API) depends on these interfaces, not on Scapy directly, so
the capture backend can be swapped or mocked in tests without raw sockets.
"""
