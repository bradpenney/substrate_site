#!/usr/bin/env python3
"""Write src/data/sections.json: the one place the site's structure is defined.

Each section's topics are in reading order. A page is named by its path on the
old site, which is also its path here, so navigation can change without a URL
changing. A page from another section is written with a leading slash.

    python3 tools/sections.py            # write src/data/sections.json
    python3 tools/sections.py --check    # fail if it is stale
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "data" / "sections.json"


def pages(prefix: str, names: str) -> list[str]:
    return [prefix + n for n in names.split()]


def topic(slug: str, name: str, about: str, *groups: list[str]) -> dict:
    out = {"slug": slug, "name": name, "about": about, "pages": [p for g in groups for p in g]}
    if slug in PACE:
        out["pace"] = PACE[slug]
    return out


# A topic's PACE ladder: what to do as each way of working fails. These are
# Brad's judgement, so each is a draft (and says so on the page) until he has
# approved it and "draft" is removed.
PACE = {
    "networking": {
        "draft": True,
        "goal": "Reach an app when its public address stops answering",
        "rungs": [
            "Its hostname, through the [Gateway](/k8s/efficiency/networking/gateway_api/).",
            "A [LoadBalancer Service](/k8s/essentials/loadbalancer_services/) straight to the app, which leaves out the hostname routing.",
            "`kubectl port-forward` to one Pod, which leaves out the Service and everything in front of it.",
            "`kubectl exec` into the Pod and ask the app from inside. If that fails, the network was never the problem.",
        ],
    },
}


# old: pages of the old site that only introduced a tier or a group. Their
# addresses redirect to the topic or section that replaces them.
SECTIONS = {
    "gitops": {
        "name": "GitOps", "repo": "exploring_gitops", "colour": "#5cc8c0",
        "blurb": "Git holds the state you want, and the cluster keeps changing itself to match.",
        "topics": [
            topic("flux", "Working with Flux", "What changes for you when a cluster is run from Git: where a change goes, how it arrives, and how to see what Flux is doing with it.",
                  pages("day_one/", "what_is_gitops your_flux_workflow reading_flux_status flux_resources"), pages("essentials/", "many_environments")),
            topic("platform", "Delivering a Platform", "The platform's own services, such as DNS, certificates and the front door, delivered the same way as the apps.",
                  pages("essentials/", "deploying_the_edge_stack")),
        ],
        "old": {"day_one/overview": "flux", "essentials/overview": "platform"},
    },
    "k8s": {
        "name": "Kubernetes", "repo": "exploring_kubernetes", "colour": "#6cb2f0",
        "blurb": "Every object is a record of what someone wants, and a controller works to make it true.",
        "topics": [
            topic("first_deployment", "Your First Deployment", "What the cluster is for, how to reach it, and what each kubectl command did once your app is running.",
                  pages("day_one/", "what_is_kubernetes kubectl/access kubectl/first_deploy kubectl/commands kubectl/understanding kubectl/contexts")),
            topic("helm", "Deploying with Helm", "The same first deployment by the other common route: a chart somebody else wrote, and the objects it makes for you.",
                  pages("day_one/helm/", "access first_deploy commands understanding")),
            topic("core_objects", "Core Objects", "The control plane, then the five objects everything else is built from. Each article uses the ones before it.",
                  pages("essentials/", "architecture pods services config_and_secrets namespaces labels_selectors")),
            topic("workloads", "Workloads", "What you create day to day, and the two settings every production container needs: resource requests and health probes.",
                  pages("essentials/", "deployments replicasets jobs_cronjobs resource_requests_limits probes")),
            topic("networking", "Getting Traffic In", "The chain between a running Pod and a real domain name: an address, a router, a certificate and a DNS record.",
                  pages("essentials/", "loadbalancer_services"), pages("efficiency/networking/", "gateway_api"),
                  pages("essentials/", "ingress"), pages("efficiency/networking/", "cert_manager external_dns")),
            topic("security", "Security Essentials", "What a container may do, how credentials escape, who may do what in the cluster, the checks each Pod must pass, what each Pod may reach, and how to keep Secrets unreadable and see who asked for them.",
                  pages("essentials/", "security_context handling_secrets understanding_access pod_security_standards admission_policies network_policies"), pages("efficiency/", "secrets_at_rest audit_log")),
            topic("internals", "Under the Hood", "What picks a Node for your Pod, and what starts its containers once it lands there.",
                  pages("efficiency/", "scheduler container_runtime")),
            topic("troubleshooting", "Troubleshooting", "Reading what the cluster reports about a failure, and working back to its cause.",
                  pages("essentials/", "pod_failure_states service_connectivity stuck_terminating")),
        ],
        "old": {"day_one/overview": "first_deployment", "essentials/overview": "core_objects", "efficiency/overview": "internals"},
    },
    "containers": {
        "name": "Containers", "repo": "exploring_containers", "colour": "#6fcf8e",
        "blurb": "An isolated Linux process, packaged with everything it needs to run.",
        "topics": [
            topic("basics", "What a Container Is", "An isolated process, not a small virtual machine, and how to get one running on your own computer.",
                  pages("day_one/", "what_is_a_container getting_docker_running")),
            topic("one_app", "Containerize One App", "From a Dockerfile to an image your team can pull, and what to do when it won't start.",
                  pages("day_one/app/", "first_dockerfile build_and_run debugging sharing_with_your_team")),
            topic("monolith", "Break Up a Monolith", "Moving a large application off its virtual machines one seam at a time.",
                  pages("day_one/monolith/", "why_it_has_to_move finding_the_seams first_slice living_with_partial_migration")),
        ],
        "old": {"day_one/overview": "basics"},
    },
    "linux": {
        "name": "Linux", "repo": "exploring_linux", "colour": "#f0b44c",
        "blurb": "The operating system underneath every layer above it, from the shell to the kernel features containers use.",
        "topics": [
            topic("first_day", "First Day on a Server", "You've been given a login. How to get in, look around without breaking anything, and find out what went wrong.",
                  pages("day_one/", "getting_access orientation permissions safe_exploration reading_logs finding_docs safety_guide")),
            topic("command_line", "The Command Line", "How a command is put together, where files live, and how to find both files and answers.",
                  pages("essentials/", "command_line_fundamentals filesystem_hierarchy finding_files finding_help")),
            topic("text", "Text and Pipelines", "Small tools joined together: redirecting output, and searching it with grep.",
                  pages("essentials/", "pipes_and_redirection grep")),
            topic("users", "Users and Permissions", "Who a process runs as, and what that lets it read, write and run.",
                  pages("essentials/", "users_and_groups file_permissions")),
            topic("bash", "Bash Scripting", "From a saved command to a script you'd trust unattended.",
                  pages("essentials/bash_", "first_script variables arguments conditionals loops functions")),
            topic("processes", "Processes and Isolation", "What the kernel does with a running program: schedules it, limits it, isolates it and sometimes kills it.",
                  pages("essentials/", "processes"), pages("efficiency/", "memory_swap_oom namespaces_cgroups capabilities ssh_server")),
        ],
        "old": {"day_one/overview": "first_day", "essentials/overview": "command_line", "essentials/command_line_overview": "command_line",
                "essentials/users_access_overview": "users", "essentials/text_pipelines_overview": "text",
                "essentials/system_overview": "processes", "essentials/bash_scripting": "bash", "efficiency/overview": "processes"},
    },
    "cs": {
        "name": "Computer Science", "repo": "exploring_computer_science", "colour": "#b79af2",
        "blurb": "Why it works: the machine, the algorithms, and the theory under everyday code.",
        "topics": [
            topic("foundations", "Foundations", "What the subject is, how to break a problem down, and how to say what a solution costs.",
                  pages("", "essentials/what_is_computer_science efficiency/computational_thinking essentials/big_o_notation essentials/type_systems_basics")),
            topic("recursion", "Recursion and Data Structures", "Problems shaped like themselves, and the structures they come in.",
                  pages("", "essentials/recursion essentials/trees_basics efficiency/lists_recursive_structure")),
            topic("languages", "Languages and Parsing", "How text becomes something a machine can act on, from a pattern match to a compiler.",
                  pages("", "essentials/regular_expressions efficiency/finite_state_machines efficiency/regular_expressions efficiency/how_parsers_work efficiency/compilers_vs_interpreters")),
            topic("machine", "The Machine", "What the processor, memory and operating system do while your code runs.",
                  pages("essentials/", "cpu_and_machine_code stack_heap_virtual_memory"),
                  pages("efficiency/systems/", "operating_system_basics processes_and_threads os_scheduler x86_arm_risc")),
            topic("web", "Web and APIs", "What passes between a client and a server, and how each knows who the other is.",
                  pages("", "essentials/what_is_an_api efficiency/web/client_server_request_response efficiency/web/anatomy_of_request_response efficiency/web/http_statelessness efficiency/web/authentication_vs_authorization")),
            topic("c", "Programming in C", "The language underneath operating systems, compilers and runtimes, starting with the smallest complete program.",
                  ["/c/hello_world", "/c/what_is_a_pointer", "/c/stack_vs_heap", "/c/compilation_process"]),
        ],
        "old": {"essentials/overview": "foundations", "efficiency/overview": "languages"},
    },
    "networking": {
        "name": "Networking", "repo": "exploring_networking", "colour": "#f58f7c",
        "blurb": "How a request from outside reaches the right process, and what can stop it on the way.",
        "topics": [
            topic("packets", "Addresses and Routes", "How one machine finds another, and what the error means when it can't.",
                  pages("essentials/", "addressing/ip_addresses_and_subnets addressing/routes_and_nat troubleshooting/refused_or_timed_out")),
            topic("reaching", "Reaching a Server", "A name becomes an address, an address stands for many servers, and a tunnel gets you to the ones that aren't public.",
                  pages("essentials/", "dns/how_dns_works load_balancers/load_balancer_basics tunneling/ssh_tunnels")),
            topic("tls", "TLS and Certificates", "How a connection is secured, where that happens, and how certificates renew without anyone remembering.",
                  pages("", "essentials/tls/tls_basics essentials/tls/https_for_apis efficiency/tls/certificate_management")),
            topic("http", "HTTP and Gateways", "The path from a URL to the code that answers it, through the proxies and browser rules in between.",
                  pages("", "essentials/http/from_url_to_endpoint efficiency/api_gateways/reverse_proxies_and_gateways efficiency/http/cors_explained")),
        ],
        "old": {"essentials/overview": "reaching", "efficiency/overview": "http"},
    },
    "security": {
        "name": "Security", "colour": "#f08fc0",
        "blurb": "What each layer believes without checking, and how to make sure that it's right to.",
        "topics": [
            topic("trust", "Where Trust Comes From", "Where a system has to check, what a check rests on, and who vouches for whom.",
                  pages("essentials/", "trust_boundaries root_of_trust"), ["/cs/efficiency/security/public_key_cryptography"], pages("essentials/", "certificate_authorities"), pages("efficiency/", "tpm")),
        ],
    },
    "python": {
        "name": "Python", "repo": "exploring_python", "colour": "#9fd36a",
        "blurb": "Python for people who already have a job for it to do, one real task at a time.",
        "topics": [
            topic("starting", "Getting Started", "A clean setup, and when Python is worth reaching for instead of Bash.",
                  pages("day_one/", "setup why_python")),
            topic("scripts", "Useful First Scripts", "Checks, logs, configs and many servers at once: jobs you already do by hand.",
                  pages("day_one/", "health_check parsing_logs comparing_configs run_everywhere wrapping_bash safety_guide")),
            topic("config", "Configuration and Services", "Secrets, YAML, and checking a whole stack instead of one address.",
                  pages("", "essentials/env_and_secrets essentials/yaml efficiency/stack_health")),
        ],
        "old": {"day_one/overview": "scripts", "essentials/overview": "config", "efficiency/overview": "config"},
    },
    "tools": {
        "name": "Dev Tools", "repo": "exploring_software_development_tools", "colour": "#d8c27a",
        "blurb": "The terminal toolkit that makes every other layer quicker to work on.",
        "topics": [
            topic("git", "Git and GitHub", "Recording your own work, then sharing it without stepping on anyone else's.",
                  pages("", "essentials/git/git_basics essentials/git/git_collaboration efficiency/git_workflows efficiency/github_cli")),
            topic("terminal", "Living in the Terminal", "Editing, searching and staying connected on a machine with no desktop.",
                  pages("", "essentials/vim_survival_mode essentials/terminal_diagnostics efficiency/ssh_mastery efficiency/tmux efficiency/fzf_advanced efficiency/multiple_ai_clis_tmux")),
            topic("data", "Reading Data", "Getting the one value you need out of JSON, YAML, logs and live HTTP traffic.",
                  pages("essentials/", "jq_parsing_json yq_wrangling_yaml regex_for_sres web/inspecting_http_traffic")),
        ],
        "old": {"essentials/overview": "terminal", "efficiency/overview": "terminal"},
    },
}

# An old site with too little to be a section yet: its pages keep their own
# address and sit in another section's topic.
GUESTS = {"c": {"repo": "exploring_c", "home": "cs", "topic": "c"}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="fail if sections.json is stale; write nothing")
    args = ap.parse_args()
    text = json.dumps({"sections": SECTIONS, "guests": GUESTS}, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print("stale: src/data/sections.json (run python3 tools/sections.py)")
            return 1
        return 0
    OUT.write_text(text)
    print(f"{sum(len(t['pages']) for s in SECTIONS.values() for t in s['topics'])} articles in {len(SECTIONS)} sections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
