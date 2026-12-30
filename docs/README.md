# OpenROAD Flow GUI

### A Lightweight Desktop GUI for RTL-to-GDSII ASIC Physical Design Automation

\<p align="center">
&#x20; \<strong>Simplifying OpenROAD Flow Scripts through an Interactive Desktop Interface\</strong>
\</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Python-3.x-blue?logo=python](https://img.shields.io/badge/Python-3.x-blue?logo=python)" />
&#x20; \<img src="[https://img.shields.io/badge/GUI-Tkinter-orange](https://img.shields.io/badge/GUI-Tkinter-orange)" />
&#x20; \<img src="[https://img.shields.io/badge/EDA-OpenROAD-blue](https://img.shields.io/badge/EDA-OpenROAD-blue)" />
&#x20; \<img src="[https://img.shields.io/badge/Flow-RTL--to--GDSII-green](https://img.shields.io/badge/Flow-RTL--to--GDSII-green)" />
&#x20; \<img src="[https://img.shields.io/badge/License-TBD-lightgrey](https://img.shields.io/badge/License-TBD-lightgrey)" />
\</p>

---

## Overview

**OpenROAD Flow GUI** is a lightweight desktop application developed using Python and Tkinter to simplify the execution and monitoring of the [OpenROAD Flow Scripts (ORFS)](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts).

Traditional RTL-to-GDSII implementation requires executing multiple command-line operations, managing configuration files, monitoring logs, and manually navigating generated physical design reports and layout files.

This project provides a centralized graphical interface that enables users to configure designs, execute individual physical design stages, monitor execution, and inspect generated layout files without constantly switching between terminal windows and external applications.

The application acts as a graphical automation layer over ORFS while retaining the underlying functionality of the original OpenROAD implementation flow.

## Key Features

### 1. Interactive Design Management

- Select and configure an existing ORFS design.
- Browse the project directory through an integrated file explorer.
- Create new designs through a PDK-aware design wizard.
- Automatically generate essential design configuration and input files.

### 2. RTL-to-GDSII Flow Automation

Execute individual physical design stages or run the complete implementation pipeline.

| Stage     | Operation                                         |
| --------- | ------------------------------------------------- |
| Synthesis | RTL synthesis and netlist generation              |
| Floorplan | Die/core initialization and floorplanning         |
| Placement | Global and detailed placement                     |
| CTS       | Clock tree synthesis                              |
| Routing   | Global and detailed routing                       |
| Finishing | Physical verification and final layout generation |

The application provides dedicated stage controls and a full-flow execution option.

### 3. Live Execution Monitoring

- Background-thread execution to prevent GUI freezing.
- Real-time subprocess log streaming.
- Color-coded log output for improved readability.
- Per-stage execution indicators.
- Progress spinners and success/failure status indicators.
- Graceful execution termination.

### 4. Layout Visualization

- Integrated GDSII preview.
- Custom lightweight GDSII parser for in-application visualization.
- Open generated GDSII files directly in KLayout.
- Launch the OpenROAD GUI for physical design inspection.

### 5. Integrated Utilities

- Open generated reports directly from the interface.
- Export execution logs as text files.
- Open project files in an external editor.
- Access KLayout and OpenROAD GUI through the application toolbar.
- Tooltips for stage controls to identify the corresponding operations.

## Supported Platforms and PDKs

The application is designed to work with different technology platforms supported by OpenROAD Flow Scripts.

| Platform   | Description                           |
| ---------- | ------------------------------------- |
| ASAP7      | Predictive advanced-node platform     |
| Nangate45  | 45 nm standard-cell platform          |
| Sky130HD   | SkyWater 130 nm high-density platform |
| Sky130HS   | SkyWater 130 nm high-speed platform   |
| GF12       | GlobalFoundries 12 nm platform        |
| GF180      | GlobalFoundries 180 nm platform       |
| IHP SG13G2 | 130 nm SiGe BiCMOS platform           |

*Actual design availability depends on the installed ORFS platform files and configuration.*

## Application Workflow

The general workflow of the application is:

1. Launch the OpenROAD Flow GUI.
2. Configure the OpenROAD Flow Scripts installation directory.
3. Select an available platform and design.
4. Create a new design or load an existing one.
5. Execute the desired physical design stage.
6. Monitor execution through live logs and stage indicators.
7. Inspect generated reports and layout files.
8. Open the final GDSII layout using KLayout.

## Technology Stack

| Technology    | Purpose                           |
| ------------- | --------------------------------- |
| Python        | Core application development      |
| Tkinter / ttk | Desktop graphical interface       |
| Threading     | Non-blocking background execution |
| Subprocess    | ORFS command execution            |
| Pathlib       | File and directory management     |
| KLayout       | GDSII layout visualization        |
| OpenROAD      | Physical design implementation    |
| ORFS          | RTL-to-GDSII implementation flow  |

The GUI is implemented using Python's standard library, avoiding additional external GUI framework dependencies.

## Installation and Setup

### Prerequisites

Before running the application, ensure the following tools are installed:

- Python 3.x
- OpenROAD Flow Scripts (ORFS)
- OpenROAD
- Yosys
- GNU Make
- Bash
- KLayout (for external layout visualization)

ORFS must be properly installed and configured, with its required PDKs and dependencies available.

### 1. Clone the Repository

```bash
git clone https://github.com/Mihir-Mithani/OpenRoad_GUI.git

cd OpenRoad_GUI
```

### 2. Verify Python Installation

```bash
python3 --version
```

### 3. Launch the Application

```bash
python3 main.py
```

No separate Python GUI framework installation is required.

### 4. Configure ORFS

Configure the application with the location of your OpenROAD Flow Scripts installation.

Ensure that the ORFS environment and required executables are accessible to the application.

## Project Architecture

The application follows a modular desktop architecture:

```text
OpenROAD Flow GUI
       |
       v
Graphical User Interface
       |
       +----------------------+
       |                      |
       v                      v
Design Manager          Flow Controller
       |                      |
       v                      v
Project Configuration   Background Execution
                              |
                              v
                       Subprocess Interface
                              |
                              v
                     OpenROAD Flow Scripts
                              |
                              v
                    RTL-to-GDSII Execution
                              |
              +---------------+---------------+
              |               |               |
              v               v               v
          Reports          Logs           GDSII Files
              |               |               |
              v               v               v
        Report Viewer     Log Viewer       Layout Viewer
                                              |
                                              v
                                           KLayout
```

## Design Philosophy

The project focuses on three major objectives:

**1. Accessibility**

Make the OpenROAD physical design flow easier to operate through an intuitive graphical interface.

**2. Automation**

Reduce repetitive command-line operations and simplify design configuration and execution.

**3. Visualization**

Provide convenient access to execution logs, reports, and generated physical layouts from a centralized environment.

## Testing

The project includes automated tests to validate application functionality.

Run the test suite using:

```bash
python3 -m pytest -q
```

## Future Development

Potential areas of further development include:

- AI/ML-assisted physical design optimization.
- Machine-learning-based PPA prediction.
- Automated parameter recommendation.
- Physical design failure prediction.
- Intelligent configuration optimization.
- Enhanced visualization and reporting.
- Advanced design analytics.

These features represent potential development directions and should not be considered implemented unless available in the corresponding release.

## Contributing

Contributions, suggestions, bug reports, and feature requests are welcome.

To contribute:

1. Fork the repository.
2. Create a feature branch.
3. Implement and test your changes.
4. Submit a pull request with a clear description.

## Acknowledgements

This project builds upon the open-source EDA ecosystem, particularly:

- [The OpenROAD Project](https://github.com/The-OpenROAD-Project)
- [OpenROAD Flow Scripts](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts)
- [KLayout](https://www.klayout.de/)

Special thanks to the developers and contributors maintaining these open-source tools.

## Author

**Mihir Mithani**

GitHub: [@Mihir-Mithani](https://github.com/Mihir-Mithani)

Project Repository: [OpenRoad_GUI](https://github.com/Mihir-Mithani/OpenRoad_GUI)

---

\<p align="center">   \<strong>Making OpenROAD Physical Design Workflows More Accessible.\</strong> \</p>

