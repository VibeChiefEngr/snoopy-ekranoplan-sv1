> For the complete documentation index, see [llms.txt](https://docs.arkelectron.com/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/hardware.md). Agents can also search and read this documentation through its [MCP server](https://docs.arkelectron.com/~gitbook/mcp).

# Hardware Reference

## Specifications

| Specification            | Value                                                                                                                                                                                           |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Power monitor            | [TI INA238](https://www.ti.com/product/INA238), 0.1 mΩ shunt, I2C address 0x45                                                                                                                  |
| Regulator                | 5.2 V 6 A step-down, output over-current protection                                                                                                                                             |
| Input voltage            | 75 V maximum (12S), 10 V minimum at 6 A out                                                                                                                                                     |
| Continuous current       | 100 A battery at 20 °C ambient                                                                                                                                                                  |
| Battery input and output | Solder pads                                                                                                                                                                                     |
| Avionics output          | 6-pin Molex CLIK-Mate, matches the [ARK PAB carrier power pinout](https://docs.arkelectron.com/pages/8FoCumpSHonz9iz7bpP3#power1-6-pin-2.00mm-molex-clik-mate-502443). Two 5.2 V pins, 3 A each |
| Dimensions               | 3.7 × 2.2 × 1.3 cm                                                                                                                                                                              |
| Operating temperature    | −40 °C to +85 °C                                                                                                                                                                                |
| Storage temperature      | −40 °C to +85 °C                                                                                                                                                                                |
| Weight                   | 11.5 g                                                                                                                                                                                          |

## Wiring

The power monitor measures only the current that flows from the battery input pads to the battery output pads. Wire the ESCs and every other battery load to the output pads.

## Pinout

### 5V and I2C — 6-pin Molex CLIK-Mate

2.00 mm pitch Molex [CLIK-Mate 502494](https://www.molex.com/en-us/part-list/502494). Mating plug [5024390600](https://www.digikey.com/en/products/detail/molex/5024390600/2380425), pre-crimped wires [0797581014](https://www.digikey.com/en/products/detail/molex/0797581014/6346648).

| Pin | Signal | Voltage |
| --- | ------ | ------- |
| 1   | VBRICK | 5.2V    |
| 2   | VBRICK | 5.2V    |
| 3   | SCL    | 3.3V    |
| 4   | SDA    | 3.3V    |
| 5   | GND    | GND     |
| 6   | GND    | GND     |

## Current Rating and Cooling

The ARK 12S PAB Power Module is rated for 100A continuous battery current at 20C ambient. It is recommended to run multiple power modules in parallel if more than 100A continuous current is required.

When operating at high battery current and/or high 5V regulator output current, it is recommended to actively cool the board.

## Capacitor and TVS Diode

<figure><img src="https://1515919775-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FOwmEn1N45AR4WjMQhHlu%2Fuploads%2Fw9Or4jl7lM4esjs7ExPU%2FIMG_3824%20edited.JPG?alt=media&amp;token=38032c35-c00f-418a-971d-070901452764" alt=""><figcaption><p>12S with Capacitor and TVS Diode</p></figcaption></figure>

When operating with 12S batteries, it is recommended to solder the included capacitor and TVS diode to the output side of the board. The negative of the capacitor is indicated on the cylinder. The cathode(line) on the TVS diode should be soldered to the positive side of the output.

## Datasheet

* [ARK 12S PAB Power Module](https://github.com/ARK-Electronics/ark-hardware/blob/main/ARK_12S_PAB_Power_Module/datasheet/ARK_12S_PAB_Power_Module_Datasheet.pdf)

## 3D Model and Case

| File                                                                                                                                                                                    | Contents               |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- |
| [ARK\_12S\_PAB\_Power\_Module\_Rev\_3.0.step](https://github.com/ARK-Electronics/ark-hardware/raw/main/ARK_12S_PAB_Power_Module/model/ARK_12S_PAB_Power_Module_Rev_3.0.step)            | Board, rev 3.0         |
| [ARK\_12S\_PAB\_Power\_Module\_Rev\_3.0\_PDF3D.pdf](https://github.com/ARK-Electronics/ark-hardware/raw/main/ARK_12S_PAB_Power_Module/model/ARK_12S_PAB_Power_Module_Rev_3.0_PDF3D.pdf) | Board, rev 3.0, 3D PDF |

All files: [ARK\_12S\_PAB\_Power\_Module in ark-hardware](https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_12S_PAB_Power_Module)


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/hardware.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an access key`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
