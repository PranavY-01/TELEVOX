include 'snort.lua'
alert_json = {file=false, limit=5, fields='timestamp pkt_num proto src_ap dst_ap rule action msg'}
