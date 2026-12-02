# A fake Google Calendar for tests. TEST FIXTURE ONLY.
# It works like the real library's service.events().list/insert/patch/delete
# (...).execute(), so we can test without a Google account or internet.

import httplib2
from googleapiclient.errors import HttpError


class FakeRequest:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def execute(self):
        if self.error is not None:
            raise self.error
        return self.result


def has_tags(event, tags):
    # tags is a list like ["smart_study_student=S1", "smart_study_day=2026-11-30"]
    private = event.get("extendedProperties", {}).get("private", {})
    for tag in tags:
        key, value = tag.split("=", 1)
        if private.get(key) != value:
            return False
    return True


class FakeEvents:
    def __init__(self, calendar):
        self.calendar = calendar

    def list(self, calendarId, pageToken=None, privateExtendedProperty=None, **other):
        self.calendar.list_calls.append(pageToken)
        if self.calendar.error is not None:
            return FakeRequest(error=self.calendar.error)

        items = self.calendar.items
        if privateExtendedProperty is not None:
            matching = []
            for event in items:
                if has_tags(event, privateExtendedProperty):
                    matching.append(event)
            items = matching

        # Give back the events in small pages, like Google does.
        start = 0
        if pageToken is not None:
            start = int(pageToken)
        end = start + self.calendar.page_size
        result = {"items": items[start:end]}
        if end < len(items):
            result["nextPageToken"] = str(end)
        return FakeRequest(result=result)

    def insert(self, calendarId, body):
        if self.calendar.error is not None:
            return FakeRequest(error=self.calendar.error)
        event = dict(body)
        self.calendar.next_id += 1
        event["id"] = "event" + str(self.calendar.next_id)
        self.calendar.items.append(event)
        return FakeRequest(result=event)

    def patch(self, calendarId, eventId, body):
        for event in self.calendar.items:
            if event.get("id") == eventId:
                event.update(body)
                return FakeRequest(result=event)
        return FakeRequest(error=http_error(404))

    def delete(self, calendarId, eventId):
        for event in self.calendar.items:
            if event.get("id") == eventId:
                self.calendar.items.remove(event)
                return FakeRequest(result="")
        return FakeRequest(error=http_error(404))


class FakeCalendar:
    def __init__(self, items, page_size=2):
        self.items = items          # the events in the calendar
        self.page_size = page_size  # events per page
        self.error = None           # set this to make every call fail
        self.list_calls = []        # page tokens asked for, to check paging
        self.next_id = 0

    def events(self):
        return FakeEvents(self)


def http_error(status):
    return HttpError(httplib2.Response({"status": str(status)}), b"fake error")
