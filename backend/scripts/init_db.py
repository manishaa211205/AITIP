from app.intelligence.kb import conn, add_indicator
if __name__=='__main__':
    conn().close()
    # Synthetic examples only; replace/add verified research indicators.
    add_indicator('domain','known-malicious.example','malicious',0.98,'synthetic-seed','verified','synthetic-demo')
    add_indicator('url','http://known-malicious.example/verify','malicious',0.99,'synthetic-seed','verified','synthetic-demo')
    add_indicator('domain','example.com','benign',0.95,'synthetic-seed','verified','synthetic-demo')
    print('AITIP database initialized.')
