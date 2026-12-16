import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse

import db

router = APIRouter()


# Call starters

@router.post("/start_call/", response_class=JSONResponse)
def start_call(
    source_number: str,
    destination_number: str,
) -> dict:
    """
    Start a new emergency call session not associated with a VoIP provider ID, and log a `"START"` event in `call_logs`.

    Args:
        source_number (str): Caller phone number (must contain digits only).
        destination_number (str): Destination phone number or extension (must contain digits only).

    Returns:
        dict: Dictionary containing `new_emergency_id` (`int`), or `{"new_emergency_id": null, "error": ...}` if either phone number contains non-digit characters.

    Example response (success):
    ```json
    {
      "new_emergency_id": 12
    }
    ```

    Example response (validation error):
    ```json
    {
      "new_emergency_id": null,
      "error": "non-digits at source or destination number"
    }
    ```
    """
    if source_number.isdigit() and destination_number.isdigit():
        with db.db_transaction() as db_conn:
            with db_conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO emergencies (source_phone_number, destination_phone_number)
                    VALUES (%s, %s)
                    """,
                    (source_number, destination_number),
                )
                new_emergency_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO call_logs (
                        id_emergencia,
                        event_type,
                        source_phone_number,
                        destination_phone_number
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        new_emergency_id,
                        "START",
                        source_number,
                        destination_number,
                    ),
                )

        print("Nova emergencia entre numeros", source_number, destination_number)
        return {"new_emergency_id": new_emergency_id}
    else:
        return {
            "new_emergency_id": None,
            "error": "non-digits at source or destination number",
        }


@router.post("/start_call_asterisk/", response_class=JSONResponse)
def start_call_asterisk(
    source_number: str, destination_number: str, asterisk_id: str
) -> dict:
    """
    Start a new emergency call session associated with an Asterisk `Linkedid` (`asterisk_id`), and log a `"START"` event in `call_logs`.

    Args:
        source_number (str): Caller phone number (must contain digits only).
        destination_number (str): Destination phone number or extension (must contain digits only).
        asterisk_id (str): Unique `Linkedid` of the call in Asterisk (e.g., `"1768416225.58"`).

    Returns:
        dict: Dictionary containing `new_emergency_id` (`int`), or `{"new_emergency_id": null, "error": ...}` if `source_number` or `destination_number` contains non-digit characters.

    Example response (success):
    ```json
    {
      "new_emergency_id": 12
    }
    ```

    Example response (validation error):
    ```json
    {
      "new_emergency_id": null,
      "error": "non-digits at source or destination number"
    }
    ```
    """
    if source_number.isdigit() and destination_number.isdigit():
        with db.db_transaction() as db_conn:
            with db_conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO emergencies (
                        source_phone_number,
                        destination_phone_number,
                        asterisk_id
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (source_number, destination_number, asterisk_id),
                )
                new_emergency_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO call_logs (
                        id_emergencia,
                        event_type,
                        source_phone_number,
                        destination_phone_number
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        new_emergency_id,
                        "START",
                        source_number,
                        destination_number,
                    ),
                )

        print("Nova emergencia entre numeros", source_number, destination_number)
        return {"new_emergency_id": new_emergency_id}
    else:
        return {
            "new_emergency_id": None,
            "error": "non-digits at source or destination number",
        }


@router.post("/start_call_for_operator/", response_class=JSONResponse)
def start_call_for_operator(operator_unique_code: str) -> dict:
    """
    Start a new emergency call session linked to an operator identifier (without requiring a caller `source_number`), setting both `destination_phone_number` and `operator_unique_code`, and logging a `"START"` event in `call_logs`.

    Args:
        operator_unique_code (str): Unique identifier/code of the operator handling the session.

    Returns:
        dict: Dictionary containing `new_emergency_id` (`int`), or `{"new_emergency_id": null, "error": "<message>"}` on failure.

    Example response (success):
    ```json
    {
      "new_emergency_id": 12
    }
    ```

    Example response (error):
    ```json
    {
      "new_emergency_id": null,
      "error": "Data too long for column 'destination_phone_number' at row 1"
    }
    ```
    """
    try:
        with db.db_transaction() as db_conn:
            with db_conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO emergencies (destination_phone_number, operator_unique_code)
                    VALUES (%s, %s)
                    """,
                    (operator_unique_code, operator_unique_code),
                )
                new_emergency_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO call_logs (
                        id_emergencia,
                        event_type,
                        destination_phone_number
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (
                        new_emergency_id,
                        "START",
                        operator_unique_code,
                    ),
                )
        return {"new_emergency_id": new_emergency_id}
    except Exception as e:
        print("Error starting call interpretation:", e)
        return {"new_emergency_id": None, "error": str(e)}


# Call status changers

@router.post("/set_as_answered/")
def set_as_answered_by_number(id_emergencia: int) -> str:
    """
    Mark an emergency session as answered (`current_status = 1`) by `id_emergencia`, and log an `"ANSWERED"` event in `call_logs`.

    Args:
        id_emergencia (int): The ID of the emergency session.

    Returns:
        str: JSON string confirming the emergency was marked as answered.

    Example response:
    ```json
    "Emergency with ID 12 has been answered."
    ```
    """
    with db.db_transaction() as db_conn:
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE emergencies
                SET current_status = 1
                WHERE id = %s
                """,
                (id_emergencia,),
            )

            cursor.execute(
                """
                INSERT INTO call_logs (id_emergencia, event_type)
                VALUES (%s, %s)
                """,
                (
                    id_emergencia,
                    "ANSWERED",
                ),
            )

    return f"Emergency with ID {id_emergencia} has been answered."


@router.post("/change_destination_number/")
def change_destination_number(asterisk_id: str, new_destination_number: str) -> str:
    """
    Update `destination_phone_number` for an open emergency matching `asterisk_id` (reflecting queue routing or transfer), and log a `"TRANSFER"` event in `call_logs` with `event_data = {"from": "<old>", "to": "<new>"}`.

    Args:
        asterisk_id (str): The Asterisk `Linkedid` of the open call.
        new_destination_number (str): The new destination extension or phone number.

    Returns:
        str: JSON string confirming the destination update, or indicating that no open emergency was found for `asterisk_id`.

    Example response (updated):
    ```json
    "Destination number for call with asterisk ID 1768416225.58 has been changed to 109."
    ```

    Example response (not found):
    ```json
    "No open emergency found with asterisk ID 1768416225.58."
    ```
    """
    with db.db_transaction() as db_conn:
        with db_conn.cursor() as cursor:
            cols = ["id", "source_phone_number", "destination_phone_number"]
            cols_str = ", ".join(cols)
            cursor.execute(
                f"""
                SELECT {cols_str}
                FROM emergencies
                WHERE asterisk_id = %s AND end_time IS NULL
                """,
                (asterisk_id,),
            )
            query_results = cursor.fetchall()
            if not query_results:
                return f"No open emergency found with asterisk ID {asterisk_id}."

            emergencies = [
                {cols[n]: row[n] for n in range(len(cols))}
                for row in query_results
            ]

            emergencia = emergencies[0]
            source_number = emergencia["source_phone_number"]
            old_destination_number = emergencia["destination_phone_number"]

            cursor.execute(
                """
                UPDATE emergencies
                SET destination_phone_number = %s
                WHERE asterisk_id = %s AND end_time IS NULL
                """,
                (new_destination_number, asterisk_id),
            )

            data = json.dumps(
                {"from": old_destination_number, "to": new_destination_number}
            )

            cursor.execute(
                """
                INSERT INTO call_logs (
                    id_emergencia,
                    event_type,
                    source_phone_number,
                    destination_phone_number,
                    event_data
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    emergencia["id"],
                    "TRANSFER",
                    source_number,
                    new_destination_number,
                    data,
                ),
            )

    print("Destination number changed", asterisk_id, new_destination_number)

    return (
        f"Destination number for call with asterisk ID {asterisk_id} "
        f"has been changed to {new_destination_number}."
    )


# Call enders

@router.post("/end_call/")
def end_call(id_emergencia: int) -> str:
    """
    End an emergency session by `id_emergencia` (setting `end_time` and `current_status = 2`), and log an `"END"` event in `call_logs`.

    Args:
        id_emergencia (int): The ID of the emergency session to close.

    Returns:
        str: JSON string confirming that the call has ended.

    Example response:
    ```json
    "Call with ID 12 has ended."
    ```
    """
    with db.db_transaction() as db_conn:
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE emergencies
                SET end_time = CURRENT_TIMESTAMP(6), current_status = 2
                WHERE id = %s
                """,
                (id_emergencia,),
            )

            cols = ["id", "source_phone_number", "destination_phone_number"]
            cursor.execute(
                f"""
                SELECT {', '.join(cols)}
                FROM emergencies
                WHERE id = %s
                """,
                (id_emergencia,),
            )
            query_results = cursor.fetchall()
            if query_results:
                emergencies = [
                    {cols[n]: row[n] for n in range(len(cols))}
                    for row in query_results
                ]

                emergencia = emergencies[0]
                cursor.execute(
                    """
                    INSERT INTO call_logs (
                        id_emergencia,
                        event_type,
                        source_phone_number,
                        destination_phone_number
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        id_emergencia,
                        "END",
                        emergencia["source_phone_number"],
                        emergencia["destination_phone_number"],
                    ),
                )

    return f"Call with ID {id_emergencia} has ended."


@router.post("/end_call_by_number/")
def end_call_by_number(source_number: str, destination_number: str) -> str:
    """
    End open emergency session(s) matching `source_number` and `destination_number` (setting `end_time` and `current_status = 2`), and log an `"END"` event in `call_logs`.

    Args:
        source_number (str): Caller phone number.
        destination_number (str): Destination phone number or extension.

    Returns:
        str: JSON string confirming that the call between those numbers has ended.

    Example response:
    ```json
    "Call with source number 107 and destination number 108 has ended."
    ```
    """
    with db.db_transaction() as db_conn:
        with db_conn.cursor() as cursor:
            cursor.execute(
                """
                UPDATE emergencies
                SET end_time = CURRENT_TIMESTAMP(6), current_status = 2
                WHERE end_time IS NULL
                    AND source_phone_number = %s
                    AND destination_phone_number = %s
                """,
                (source_number, destination_number),
            )

            cursor.execute(
                """
                INSERT INTO call_logs (
                    event_type,
                    source_phone_number,
                    destination_phone_number
                )
                VALUES (%s, %s, %s)
                """,
                (
                    "END",
                    source_number,
                    destination_number,
                ),
            )

    print("Emergency ended", source_number, destination_number)

    return (
        f"Call with source number {source_number} and "
        f"destination number {destination_number} has ended."
    )


@router.post("/end_call_asterisk/")
def end_call_asterisk(asterisk_id: str) -> str:
    """
    End an open emergency session matching `asterisk_id` (setting `end_time` and `current_status = 2`), and log an `"END"` event in `call_logs`.

    Args:
        asterisk_id (str): The Asterisk `Linkedid` of the open call.

    Returns:
        str: JSON string confirming that the call (reporting its stored `source_phone_number` and `destination_phone_number`) has ended, or indicating that no open emergency was found for `asterisk_id`.

    Example response (ended):
    ```json
    "Call with source number 107 and destination number 108 has ended."
    ```

    Example response (not found):
    ```json
    "No open emergency found with asterisk ID 1768416225.58"
    ```
    """
    with db.db_transaction() as db_conn:
        with db_conn.cursor() as cursor:
            cols = ["source_phone_number", "destination_phone_number"]
            cursor.execute(
                f"""
                SELECT {', '.join(cols)}
                FROM emergencies
                WHERE asterisk_id = %s AND end_time IS NULL
                """,
                (asterisk_id,),
            )
            query_results = cursor.fetchall()
            if query_results:
                emergencies = [
                    {cols[n]: row[n] for n in range(len(cols))}
                    for row in query_results
                ]

                emergencia = emergencies[0]
                source_number = emergencia["source_phone_number"]
                destination_number = emergencia["destination_phone_number"]

                cursor.execute(
                    """
                    UPDATE emergencies
                    SET end_time = CURRENT_TIMESTAMP(6), current_status = 2
                    WHERE end_time IS NULL
                        AND asterisk_id = %s
                    """,
                    (asterisk_id,),
                )

                cursor.execute(
                    """
                    INSERT INTO call_logs (
                        event_type,
                        source_phone_number,
                        destination_phone_number
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (
                        "END",
                        source_number,
                        destination_number,
                    ),
                )
            else:
                return f"No open emergency found with asterisk ID {asterisk_id}"

    print("Emergency ended", source_number, destination_number)

    return (
        f"Call with source number {source_number} and "
        f"destination number {destination_number} has ended."
    )