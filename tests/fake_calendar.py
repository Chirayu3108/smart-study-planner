# A fake Google Calendar for tests. TEST FIXTURE ONLY.
# It works like the real library's service.events().list(...).execute(),
# so we can test without a Google account or internet.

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


class FakeEvents:
    def __init__(self, calendar):
        self.calendar = calendar

    def list(self, calendarId, timeMin, timeMax, singleEvents, orderBy, pageToken=None):
        self.calendar.list_calls.append(pageToken)
        if self.calendar.error is not None:
            return FakeRequest(error=self.calendar.error)

        # Give back the events in small pages, like Google does.
        start = 0
        if pageToken is not None:
            start = int(pageToken)
        end = start + self.calendar.page_size
        result = {"items": self.calendar.items[start:end]}
        if end < len(self.calendar.items):
            result["nextPageToken"] = str(end)
        return FakeRequest(result=result)


class FakeCalendar:
    def __init__(self, items, page_size=2):
        self.items = items          # the events in the calendar
        self.page_size = page_size  # events per page
        self.error = None           # set this to make every call fail
        self.list_calls = []        # page tokens asked for, to check paging

    def events(self):
        return FakeEvents(self)


def http_error(status):
    return HttpError(httplib2.Response({"status": str(status)}), b"fake error")
