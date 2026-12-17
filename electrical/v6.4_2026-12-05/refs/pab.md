> For the complete documentation index, see [llms.txt](https://docs.arkelectron.com/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://docs.arkelectron.com/products/power/ark-12s-pab-power-module.md). Agents can also search and read this documentation through its [MCP server](https://docs.arkelectron.com/~gitbook/mcp).

# ARK 12S PAB Power Module

A power supply and digital power monitor for Pixhawk Autopilot Bus carriers, such as the [ARK Pixhawk Autopilot Bus Carrier](https://docs.arkelectron.com/products/flight-controller/ark-pixhawk-autopilot-bus-carrier.md).

<a href="https://arkelectron.com/product/ark-12s-pab-power-module/" class="button primary" data-icon="cart-shopping">Buy</a> <a href="https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_12S_PAB_Power_Module/model" class="button secondary" data-icon="cube">3D model</a> <a href="https://github.com/ARK-Electronics/ark-hardware/blob/main/ARK_12S_PAB_Power_Module/datasheet/ARK_12S_PAB_Power_Module_Datasheet.pdf" class="button secondary" data-icon="file-pdf">Datasheet</a>

* **Output:** 5.2 V 6 A avionics, 6-pin Molex CLIK-Mate
* **Battery:** 4S to 12S, 75 V maximum, 100 A continuous, solder pads
* **Power monitor:** TI INA238, I2C
* **Autopilots:** PX4, ArduPilot
* **Compliance:** USA built, NDAA

## Documentation

* [Hardware Reference](https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/hardware.md)
* [PX4 Instructions](https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/px4-instructions.md)
* [ArduPilot Instructions](https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/ardupilot-instructions.md)


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://docs.arkelectron.com/products/power/ark-12s-pab-power-module.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an access key`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
