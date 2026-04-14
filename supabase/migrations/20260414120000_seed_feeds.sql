-- Seed recommended RSS feeds into the feeds table.
-- These are fetched hourly by the ingest-feeds Edge Function via pg_cron.

INSERT INTO public.feeds (url, title, is_active) VALUES
  -- Financial Times (public RSS)
  ('https://www.ft.com/rss/home',                          'FT – Home',              true),
  ('https://www.ft.com/markets?format=rss',                'FT – Markets',           true),
  ('https://www.ft.com/technology?format=rss',             'FT – Technology',        true),
  ('https://www.ft.com/world?format=rss',                  'FT – World',             true),

  -- Deep analysis
  ('https://www.economist.com/finance-and-economics/rss.xml', 'The Economist – Finance', true),
  ('https://www.economist.com/business/rss.xml',           'The Economist – Business', true),
  ('https://feeds.hbr.org/harvardbusiness',                'Harvard Business Review', true),

  -- Breaking / wire
  ('https://feeds.reuters.com/reuters/businessNews',       'Reuters – Business',     true),
  ('https://feeds.reuters.com/reuters/financialNews',      'Reuters – Finance',      true),

  -- Technology & Innovation
  ('https://www.technologyreview.com/feed/',               'MIT Technology Review',  true),

  -- Markets & investing
  ('https://hnrss.org/frontpage',                          'Hacker News',            true)
ON CONFLICT (url) DO NOTHING;
