from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_FILE = PROJECT_DIR / "reports" / "aws_architecture.png"


def add_box(axis, x, y, width, height, text, facecolor, edgecolor="#486581",
            fontsize=10, linewidth=1.4, radius=0.12):
    box = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle=f"round,pad=0.08,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=2,
    )
    axis.add_patch(box)
    axis.text(
        x + width / 2,
        y + height / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color="#243b53",
        wrap=True,
        zorder=3,
    )


def add_arrow(
    axis,
    start,
    end,
    color="#334e68",
    connectionstyle="arc3,rad=0",
    arrowstyle="-|>",
    zorder=4,
):
    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle=arrowstyle,
        mutation_scale=15,
        linewidth=1.7,
        color=color,
        connectionstyle=connectionstyle,
        zorder=zorder,
    )
    axis.add_patch(arrow)


def build_diagram():
    figure, axis = plt.subplots(figsize=(17, 9))
    axis.set_xlim(0, 17)
    axis.set_ylim(0, 9)
    axis.axis("off")
    figure.patch.set_facecolor("white")

    axis.text(
        0.35,
        8.6,
        "Deployed AWS benchmark and B6 availability architecture",
        fontsize=18,
        fontweight="bold",
        color="#102a43",
    )
    axis.text(
        0.35,
        8.15,
        "AWS Region: eu-north-1 (Europe/Stockholm)  |  AZs verified from the VPC resource map",
        fontsize=10,
        color="#486581",
    )

    vpc = FancyBboxPatch(
        (1.8, 1.0),
        9.5,
        6.8,
        boxstyle="round,pad=0.12,rounding_size=0.18",
        facecolor="#f5f8fc",
        edgecolor="#243b53",
        linewidth=2,
        zorder=0,
    )
    axis.add_patch(vpc)
    axis.text(
        2.05,
        7.48,
        "Custom VPC: cloud-wasm-vpc (vpc-00b14d030faf1ff32)  |  10.0.0.0/16",
        fontsize=12,
        fontweight="bold",
        color="#102a43",
        zorder=1,
    )

    for x, label in (
        (2.05, "Availability Zone eu-north-1a"),
        (6.55, "Availability Zone eu-north-1b"),
    ):
        zone = FancyBboxPatch(
            (x, 2.95),
            4.25,
            4.35,
            boxstyle="round,pad=0.08,rounding_size=0.14",
            facecolor="#ffffff",
            edgecolor="#829ab1",
            linewidth=1.2,
            linestyle="--",
            zorder=1,
        )
        axis.add_patch(zone)
        axis.text(
            x + 2.125,
            7.02,
            label,
            ha="center",
            fontsize=10,
            fontweight="bold",
            color="#334e68",
            zorder=2,
        )

    add_box(
        axis,
        2.25,
        5.0,
        3.85,
        1.85,
        "Public subnet\ncloud-wasm-subnet-public1-eu-north-1a\nCIDR: 10.0.0.0/20\nB6 ALB node | HTTP:80\nBenchmark EC2: c7i-flex.large\nDocker | WASI | 12 GiB encrypted gp3\nCloudWasmEc2S3Role | public route",
        "#e3f2fd",
        fontsize=8.1,
    )
    add_box(
        axis,
        2.25,
        3.2,
        3.85,
        1.5,
        "Private subnet\ncloud-wasm-subnet-private1-eu-north-1a\nCIDR: 10.0.128.0/20\nB6 ASG: t3.micro | HTTP:8080\n8 GiB encrypted gp3 | no NAT",
        "#edf2f7",
        fontsize=7.8,
    )
    add_box(
        axis,
        6.75,
        5.0,
        3.85,
        1.85,
        "Public subnet\ncloud-wasm-subnet-public2-eu-north-1b\nCIDR: 10.0.16.0/20\nB6 ALB node | HTTP:80\nRoute: cloud-wasm-rtb-public",
        "#e3f2fd",
        fontsize=8.1,
    )
    add_box(
        axis,
        6.75,
        3.2,
        3.85,
        1.5,
        "Private subnet\ncloud-wasm-subnet-private2-eu-north-1b\nCIDR: 10.0.144.0/20\nB6 ASG: t3.micro | HTTP:8080\n8 GiB encrypted gp3 | no NAT",
        "#edf2f7",
        fontsize=7.8,
    )

    add_box(
        axis,
        12.0,
        6.35,
        3.2,
        1.25,
        "B6 listener and target-group details\ncloud-wasm-b6-alb | HTTP:80\nTarget group: HTTP:8080 /health\nMapped to both public subnets\nASG: min 2 | desired 2 | max 3\nCPU target 50% (scale-out untested)",
        "#e8eaf6",
        edgecolor="#5c6bc0",
        fontsize=8.5,
    )
    add_arrow(axis, (4.17, 5.0), (4.17, 4.7), color="#5c6bc0")
    add_arrow(axis, (8.67, 5.0), (8.67, 4.7), color="#5c6bc0")

    add_box(
        axis,
        3.65,
        1.35,
        4.7,
        0.85,
        "cloud-wasm-vpce-s3 | S3 Gateway Endpoint\nAssociated with the two private route tables\nB6 demo service does not use S3",
        "#e6fffa",
        edgecolor="#2f855a",
        fontsize=8.8,
    )

    add_box(
        axis,
        0.05,
        6.2,
        1.5,
        0.85,
        "Operator\nSSH TCP/22\nMy IP only",
        "#fff8e1",
        fontsize=9,
    )
    add_box(
        axis,
        0.05,
        4.9,
        1.5,
        0.75,
        "cloud-wasm-igw\nInternet Gateway",
        "#fff3e0",
        fontsize=9,
    )
    add_arrow(axis, (0.7, 6.2), (0.7, 5.66))
    add_arrow(axis, (1.55, 5.28), (2.25, 5.28), arrowstyle="<|-|>")
    axis.text(
        1.78,
        5.48,
        "public route",
        fontsize=8,
        color="#486581",
        ha="center",
    )

    add_box(
        axis,
        12.0,
        4.0,
        3.2,
        2.2,
        "Private S3 bucket\nraw/ inputs\nprocessed/ reserved\nresults/ CSVs\nBlock Public Access | Versioned\nSSE-S3 | Standard",
        "#fff8e1",
        edgecolor="#b7791f",
        fontsize=10,
    )
    add_arrow(
        axis,
        (0.8, 4.9),
        (0.8, 0.65),
        color="#2f855a",
        arrowstyle="<|-|>",
        zorder=1,
    )
    add_arrow(
        axis,
        (0.8, 0.65),
        (13.35, 0.65),
        color="#2f855a",
        arrowstyle="<|-|>",
        zorder=1,
    )
    add_arrow(
        axis,
        (13.35, 0.65),
        (13.35, 4.0),
        color="#2f855a",
        arrowstyle="<|-|>",
        zorder=1,
    )
    axis.text(
        7.4,
        0.82,
        "Benchmark EC2 S3 traffic uses the public route / IGW; B6 ASG uses both private subnets",
        fontsize=7.8,
        color="#276749",
        ha="center",
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.95, "pad": 2},
        zorder=5,
    )

    axis.text(
        0.2,
        0.35,
        "B3 storage evidence verified. B6 ALB and ASG deployed across two AZs; CPU scale-out was not tested. B7 CloudWatch is deployed.",
        fontsize=8,
        color="#7b341e",
    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT_FILE, dpi=200, bbox_inches="tight")
    plt.close(figure)
    print(f"Saved {OUTPUT_FILE}")


if __name__ == "__main__":
    build_diagram()
