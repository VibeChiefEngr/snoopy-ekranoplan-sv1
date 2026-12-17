> For the complete documentation index, see [llms.txt](https://docs.arkelectron.com/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/ardupilot-instructions.md). Agents can also search and read this documentation through its [MCP server](https://docs.arkelectron.com/~gitbook/mcp).

# ArduPilot Instructions

## ArduPilot Setup

1. Set the [BATTx\_MONITOR](https://ardupilot.org/copter/docs/common-power-module-configuration-in-mission-planner.html#other-types-of-power-modules-smart-batteries) parameter to INA2XX
2. Set the [BATTX\_SHUNT](https://ardupilot.org/copter/docs/parameters.html#batt-shunt-battery-monitor-shunt-resistor) parameter to 0.0001
3. Set the [BATTx\_MAX\_AMPS](https://ardupilot.org/copter/docs/parameters.html#batt-max-amps-battery-monitor-max-current) parameter above the vehicle's peak current. Readings clip at this value, which defaults to 90 A
4. Set the [BATTn\_I2C\_BUS](https://ardupilot.org/copter/docs/parameters.html#batt2-i2c-bus-battery-monitor-i2c-bus-number) parameter to match the power connector the module is plugged into: `1` for Power 1, `2` for Power 2, `3` for Power 3
5. Reboot the flight controller

{% hint style="warning" %}
The bus numbers above apply to ARK flight controllers and the Pixhawk 6X. On other flight controllers, set `BATTn_I2C_BUS` to the ArduPilot bus number of the I2C port the module is wired to. Cube Orange power ports are analog and have no I2C.
{% endhint %}


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/ardupilot-instructions.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an access key`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
