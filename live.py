"""Reads public YouTube counts and adds them to live.json. Key comes from the YT_KEY secret. Run: python live.py [old.json]"""
import datetime as dt, json, os, sys, urllib.parse, urllib.request

CHANNEL = 'UCUVCMSblqv71lXR5va2wdnQ'
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

def add(old, videos, now):
    """One reading per video per run; the history is what draws the curve."""
    known = {v['id']: v for v in old.get('youtube', [])}
    out = []
    for v in videos:
        s = v['statistics']
        at = dt.datetime.fromisoformat(v['snippet']['publishedAt'].replace('Z', '+00:00'))
        views, age = int(s.get('viewCount', 0)), round((now-at).total_seconds()/60)
        pts = known.get(v['id'], {}).get('pts', [])
        if age <= 14*1440: pts = pts+[[age, views]]
        out.append(dict(id=v['id'], at=at.astimezone(IST).strftime('%Y-%m-%dT%H:%M'), views=views,
                        likes=int(s.get('likeCount', 0)), comments=int(s.get('commentCount', 0)), pts=pts))
    return dict(read_at=now.astimezone(IST).strftime('%d %b, %I:%M %p'), youtube=out)

def get(path, **q):
    q['key'] = os.environ['YT_KEY']
    try:
        with urllib.request.urlopen(f'https://www.googleapis.com/youtube/v3/{path}?{urllib.parse.urlencode(q)}', timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e: sys.exit(f'YouTube said {e.code}: {e.read().decode()[:300]}')   # never print the address: it holds the key

if __name__ == '__main__':
    old = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and os.path.getsize(sys.argv[1]) else {}
    ids = [i['contentDetails']['videoId'] for i in get('playlistItems', part='contentDetails', playlistId='UU'+CHANNEL[2:], maxResults=50)['items']]
    videos = get('videos', part='snippet,statistics', id=','.join(ids))['items']
    assert videos, 'no videos came back'
    json.dump(add(old, videos, dt.datetime.now(dt.timezone.utc)), open('live.json', 'w'), separators=(',', ':'))
    print('ok', len(videos), 'videos')
