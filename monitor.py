
"""
Linux System Monitor

Monitors system resources, running processes and overall system health
using Python and psutil.
"""

import argparse
import logging
import os
import platform
import socket
import time
from typing import TypedDict
import psutil


class ProcessInfo(TypedDict):
    """Describe the information collected about a running process."""

    pid: int
    name: str | None
    cpu_percent: float | None
    memory_percent: float | None

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    filename="logs/monitor.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

def get_cpu_usage() -> float:
    """Return the current CPU utilisation percentage."""
    return psutil.cpu_percent(interval=1)


def get_memory_usage() -> float:
    """Return the current memory utilisation percentage."""
    memory = psutil.virtual_memory()
    return memory.percent


def get_disk_usage() -> float:
    """Return the current disk utilisation percentage."""
    disk = psutil.disk_usage("/")
    return disk.percent


def get_network_usage(interval: float = 1.0) -> dict[str, int]:
    """
    Return network bytes sent and received during the specified interval.

    Args:
        interval: Number of seconds between network measurements.

    Returns:
        A dictionary containing bytes sent and bytes received.
    """
    network_before = psutil.net_io_counters()

    time.sleep(interval)

    network_after = psutil.net_io_counters()

    bytes_sent = network_after.bytes_sent - network_before.bytes_sent
    bytes_received = network_after.bytes_recv - network_before.bytes_recv

    return {
        "bytes_sent": bytes_sent,
        "bytes_received": bytes_received
    }


def get_hostname() -> str:
    """Return the hostname of the current machine."""
    return socket.gethostname()


def get_system_info() -> dict[str, str]:
    """Return operating system and hardware architecture information."""
    return {
        "OS": platform.system(),
        "OS Version": platform.release(),
        "Architecture": platform.machine(),
        "CPU": platform.processor()
    }


def get_uptime() -> tuple[int, int]:
    """Return system uptime as a tuple of hours and minutes."""
    boot_time = psutil.boot_time()
    current_time = time.time()

    uptime_seconds = current_time - boot_time

    hours = int(uptime_seconds // 3600)
    minutes = int((uptime_seconds % 3600) // 60)

    return hours, minutes


def get_processes() -> list[ProcessInfo]:
    """
    Return running processes sorted by CPU utilisation.

    Processes that disappear or cannot be accessed are skipped.
    """
    processes: list[ProcessInfo] = []

    for process in psutil.process_iter(
        ["pid", "name", "cpu_percent", "memory_percent"]
    ):
        try:
            info = process.info

            process_info: ProcessInfo = {
                "pid": info["pid"],
                "name": info["name"],
                "cpu_percent": info["cpu_percent"],
                "memory_percent": info["memory_percent"]
            }

            processes.append(process_info)

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            continue

    processes.sort(
        key=lambda process: process["cpu_percent"] or 0,
        reverse=True
    )

    return processes


def check_health(
    cpu_usage: float,
    memory_usage: float,
    disk_usage: float,
    warning_threshold: float,
    critical_threshold: float
) -> list[str]:
    """
    Check resource usage against warning and critical thresholds.

    Returns:
        A list containing any warning or critical messages.
    """
    warnings: list[str] = []

    resources = {
        "CPU": cpu_usage,
        "Memory": memory_usage,
        "Disk": disk_usage
    }

    for resource, usage in resources.items():

        if usage >= critical_threshold:
            warnings.append(
                f"CRITICAL: {resource} usage is {usage}%"
            )

        elif usage >= warning_threshold:
            warnings.append(
                f"WARNING: {resource} usage is {usage}%"
            )

    return warnings


def log_health_status(warnings: list[str]) -> None:
    """Write system health warnings or healthy status to the log."""
    if warnings:
        for warning in warnings:
            logging.warning(warning)
    else:
        logging.info("System health: HEALTHY")


def parse_arguments() -> argparse.Namespace:
    """Parse and validate command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Linux System Monitoring Tool"
    )

    parser.add_argument(
        "--watch",
        action="store_true",
        help="Continuously monitor the system"
    )

    parser.add_argument(
        "--warning",
        type=float,
        default=80,
        help="Warning threshold for resource usage (default: 80%%)"
    )

    parser.add_argument(
        "--critical",
        type=float,
        default=90,
        help="Critical threshold for resource usage (default: 90%%)"
    )

    args = parser.parse_args()

    if not 0 <= args.warning <= 100:
        parser.error("Warning threshold must be between 0 and 100.")

    if not 0 <= args.critical <= 100:
        parser.error("Critical threshold must be between 0 and 100.")

    if args.warning >= args.critical:
        parser.error("Warning threshold must be lower than critical threshold.")

    return args


def clear_screen() -> None:
    """Clear the terminal screen."""
    os.system("clear")


def run_monitor(
    warning_threshold: float,
    critical_threshold: float
) -> None:
    """Collect system metrics, evaluate health and display the results."""
    clear_screen()

    cpu_usage = get_cpu_usage()
    memory_usage = get_memory_usage()
    disk_usage = get_disk_usage()
    network_usage = get_network_usage()
    hostname = get_hostname()
    system_info = get_system_info()
    uptime_hours, uptime_minutes = get_uptime()
    processes = get_processes()

    warnings = check_health(
        cpu_usage,
        memory_usage,
        disk_usage,
        warning_threshold,
        critical_threshold
    )

    log_health_status(warnings)

    print("=" * 60)
    print("                 LINUX SYSTEM MONITOR")
    print("=" * 60)

    print("\nSYSTEM")
    print("-" * 60)
    print(f"Hostname:     {hostname}")
    print(f"OS:           {system_info['OS']}")
    print(f"OS Version:   {system_info['OS Version']}")
    print(f"Architecture: {system_info['Architecture']}")
    print(f"Uptime:       {uptime_hours} hours, {uptime_minutes} minutes")

    print("\nRESOURCES")
    print("-" * 60)
    print(f"CPU Usage:    {cpu_usage}%")
    print(f"Memory Usage: {memory_usage}%")
    print(f"Disk Usage:   {disk_usage}%")
    print(
        f"Network Sent: "
        f"{network_usage['bytes_sent'] / (1024 ** 2):.2f} MB/s"
    )
    print(
        f"Network Received: "
        f"{network_usage['bytes_received'] / (1024 ** 2):.2f} MB/s"
    )

    print("\nSYSTEM HEALTH")
    print("-" * 60)

    if warnings:
        for warning in warnings:
            print(warning)
    else:
        print("Status: HEALTHY")

    print("\nTOP PROCESSES")
    print("-" * 60)

    for process in processes[:5]:
        cpu_percent = process["cpu_percent"] or 0.0
        memory_percent = process["memory_percent"] or 0.0
        process_name = process["name"] or "Unknown"

        print(
            f"PID: {process['pid']} | "
            f"CPU: {cpu_percent}% | "
            f"Memory: {memory_percent:.1f}% | "
            f"Name: {process_name}"
        )


def main() -> None:
    """Run the system monitor using the supplied command-line arguments."""
    args = parse_arguments()

    try:
        if args.watch:
            while True:
                run_monitor(args.warning, args.critical)
                time.sleep(5)
        else:
            run_monitor(args.warning, args.critical)

    except KeyboardInterrupt:
        print("\nMonitoring stopped.")


if __name__ == "__main__":
    main()
