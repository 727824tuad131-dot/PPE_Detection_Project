# PPE Detection Project – API Documentation

## 1. Base URL

```text
http://127.0.0.1:5000
```

## 2. Home API

**Method:** GET

**Endpoint:** `/`

**Purpose:** Check whether the Flask API is running.

**Example Response:**

```text
PPE Detection API is running
```

**Status:** 200 OK

---

## 3. Video Upload API

**Method:** POST

**Endpoint:** `/upload`

**Purpose:** Upload a video for processing.

**Request Body:** Form Data

| Key | Type |
|---|---|
| video | File |

**Example Response:**

```json
{
  "filename": "456a08cd02884002b0bfae77563ff521.mp4",
  "message": "Video uploaded successfully",
  "status": "uploaded",
  "video_id": 3
}
```

**Status:** 201 Created

---

## 4. Video Status API

**Method:** GET

**Endpoint:** `/videos/{video_id}/status`

**Purpose:** Check the processing status of an uploaded video.

**Example Request:**

```text
GET /videos/3/status
```

**Example Response:**

```json
{
  "status": "done",
  "video_id": 3
}
```

**Status:** 200 OK

---

## 5. Save Violation API

**Method:** POST

**Endpoint:** `/violations`

**Purpose:** Save violation details and worker snapshot.

**Request Body:** Form Data

| Key | Type |
|---|---|
| video_id | Text |
| track_id | Text |
| frame_number | Text |
| missing_ppe | Text |
| confidence | Text |
| x1 | Text |
| y1 | Text |
| x2 | Text |
| y2 | Text |
| image | File |

**Example Response:**

```json
{
  "confidence": 0.95,
  "message": "Violation saved successfully",
  "missing_ppe": "helmet, gloves",
  "track_id": 1,
  "video_id": 2,
  "violation_id": 1
}
```

**Status:** 201 Created

---

## 6. Get All Violations API

**Method:** GET

**Endpoint:** `/violations`

**Purpose:** Retrieve all violation records from the database.

**Example Response:**

```json
{
  "count": 1,
  "violations": [
    {
      "id": 1,
      "video_id": 2,
      "track_id": 1,
      "frame_number": 100,
      "missing_ppe": "helmet, gloves",
      "confidence": 0.95,
      "snapshot_path": "snapshots/violation_example.jpg",
      "snapshot_url": "http://127.0.0.1:5000/snapshots/violation_example.jpg",
      "status": "open",
      "created_at": "2026-11-20 14:54:17"
    }
  ]
}
```

**Status:** 200 OK

---

## 7. Violation Filters API

**Method:** GET

**Endpoint:** `/violations`

**Purpose:** Retrieve violations using optional filters.

**Optional Query Parameters:**

| Parameter | Example |
|---|---|
| video_id | `video_id=2` |
| status | `status=open` |
| from | `from=2026-11-20` |
| to | `to=2026-11-20` |

**Example Requests:**

Filter by video ID:

```text
/violations?video_id=2
```

Filter by status:

```text
/violations?status=open
```

Filter by start date:

```text
/violations?from=2026-11-20
```

Filter by end date:

```text
/violations?to=2026-11-20
```

Combined filters:

```text
/violations?video_id=2&status=open&from=2026-11-20&to=2026-11-20
```

**Example Response:**

```json
{
  "count": 1,
  "violations": [
    {
      "id": 1,
      "video_id": 2,
      "track_id": 1,
      "frame_number": 100,
      "missing_ppe": "helmet, gloves",
      "confidence": 0.95,
      "snapshot_path": "snapshots/violation_example.jpg",
      "snapshot_url": "http://127.0.0.1:5000/snapshots/violation_example.jpg",
      "status": "open",
      "created_at": "2026-11-20 14:54:17"
    }
  ]
}
```

**Status:** 200 OK

---

## 8. Snapshot API

**Method:** GET

**Endpoint:** `/snapshots/{filename}`

**Purpose:** Retrieve and display the saved violation snapshot.

**Example Request:**

```text
GET /snapshots/violation_example.jpg
```

**Example Response:** Image file.

**Status:** 200 OK

---

## 9. CORS Configuration

CORS is enabled in the Flask backend to allow frontend API requests.

```python
from flask_cors import CORS

CORS(app)
```

---

## 10. API Testing Summary

| API | Method | Result |
|---|---|---|
| Home | GET | Passed |
| Upload Video | POST | Passed |
| Video Status | GET | Passed |
| Save Violation | POST | Passed |
| Get Violations | GET | Passed |
| Violation Filters | GET | Passed |
| Snapshot | GET | Passed |

---

## 11. Technology Stack

- **Backend:** Python Flask
- **Database:** SQLite
- **API Testing Tool:** Thunder Client
- **CORS:** Flask-CORS

## 12. Notes

- All API endpoints use the base URL `http://127.0.0.1:5000`.
- Video uploads use the form-data key `video`.
- Violation snapshots use the form-data key `image`.
- Violation filters are optional.
- The frontend can use the `snapshot_url` field to display violation images.
- Background processing is currently simulated using a temporary delay (`time.sleep(5)`).
- Actual YOLO detection and automatic violation saving will be integrated with Person B's detection pipeline.
