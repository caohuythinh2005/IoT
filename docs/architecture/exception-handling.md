# Exception handling

What the system does when a deposit, pickup or forced opening does not go as planned. The normal flow is in
[system overview](system-overview.md#deposit-and-pickup-sequence); states are defined in
[state machines](../interfaces/state-machines.md) (compartment) and
[data model](data-model.md#shipment-lifecycle) (shipment).

## Deposit

| Situation | Behaviour |
|---|---|
| Recipient email missing or invalid | `422` |
| No compartment available | `409` with the reason for each compartment; logged as `DEPOSIT_REFUSED` |
| Cabinet silent for more than 60 s | `409` saying that the cabinet is disconnected |
| Broker disconnected | `503`; nothing was sent |
| Two shippers choose the same compartment | One active shipment per compartment: the second gets `409` |
| Cabinet refuses the command | Shipment `cancelled`; the web app shows the result |
| Cabinet never takes up the command | Shipment `cancelled` 30 s later, once live telemetry shows that the cabinet does not hold it |
| Door not opened, or shut without a parcel | The lock releases again every 10 s until the action window ends (5 minutes on the board), then `FAULT` |
| Door left open | Buzzer after 60 s, repeated every 10 s; `FAULT` when the action window ends |
| Parcel reading flickers | A value counts only after it holds for 1 s (door open) or 2 s (door shut), plus 5 s if shutting the door changed it |
| Reading still unsteady 10 s after the door shuts | LCD shows `Item sensor unsure`; the administrator gets an email |
| Power lost during the operation | The compartment restarts in `FAULT` and the shipment becomes `fault` |
| Network lost during the operation | The cabinet finishes by itself and sends the stored events after reconnecting |

## Code delivery

| Situation | Behaviour |
|---|---|
| Mail server fails | Retried with growing delays, up to 2 minutes; logged as `CODE_SEND_FAILED`. The web app shows a warning after 5 minutes |
| Backend stops while sending | The code is sent after the restart. With several backends another one takes over after 60 s. A duplicate email is possible, a second pickup is not |

## Pickup

| Situation | Behaviour |
|---|---|
| Nothing to collect | The keypad takes a code only while a compartment is `OCCUPIED` |
| Wrong, used or expired code | `denied`, counted as a failure |
| Three failures in a row | Keypad blocked for 120 s, buzzer for 5 s, email to the administrator |
| Backend unreachable for 10 s | LCD shows that the server is unavailable; the code is not used up |
| Clock not synchronized | The request is not sent; the LCD says so |
| Grant refused by the cabinet, or not acted on for 30 s | The shipment returns to `ready` and the code works again |
| Door not opened, or shut with the parcel still inside | The lock releases again every 10 s, without a new code, until the action window ends |
| Parcel not collected within 24 h | The code expires; the parcel stays and is counted as uncollected. An administrator opens the compartment |

## Forced opening

| Situation | Behaviour |
|---|---|
| Not an administrator | `403` |
| Cabinet disconnected | `503`; no command is sent |
| Cabinet refuses or accepts | The result is shown in the web app and logged |
| Door never opened | The compartment returns to its previous state and the shipment is unchanged |
| Door opened | The active or faulty shipment of that compartment is `cancelled` |
| Shut empty | `EMPTY` |
| Shut with a parcel inside | `EXPIRED`: no code can collect it; open it again to remove the parcel |

## Incidents

| Situation | Behaviour |
|---|---|
| Door forced open on a stored parcel | `FAULT`, buzzer, and an email to the administrator |
| Door opened on an empty compartment | `FAULT` |
| Cabinet restarts with a parcel inside | The compartment stays `OCCUPIED` and the code stays valid |
| Backend restarts | Shipments are kept; new deposits wait for fresh telemetry |

## Open questions

Not implemented, and in need of a product decision:

- Refuse a deposit when the parcel fits no compartment. Today only the web and Android apps compare sizes.
- Let a shipper cancel a `pending` shipment, or correct a mistyped email address.
- Resend a code or issue a new one, and remind the recipient before it expires.
- Tell the recipient that a code has expired instead of reporting a wrong code.
- Notify the shipper and the recipient when an administrator cancels their shipment.
- Require a reason for a forced opening. A default text is used when it is empty.
