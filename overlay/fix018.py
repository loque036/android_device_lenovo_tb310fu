#!/usr/bin/env python3
# fix018: Bluetooth audio silent after two audio devices connect at the same time
#
# What was wrong: when two Bluetooth audio devices connect at about the same time (for example
# headphones and a speaker that both reconnect after boot), the A2DP layer below btif can drop
# the media channel of a device that btif already has in the Opened state and try to open it
# again. If that second open fails, BTA reports BTA_AV_OPEN_EVT with a failure status, and the
# Opened state ignored it ("Unhandled event=BTA_AV_OPEN_EVT"). btif kept the device as
# connected, the start request from the audio HAL (kFlagPendingStart) was never answered, and
# the vendor Bluetooth audio HAL stayed in STARTING: every write failed and the speaker got
# nothing. Exact problem (run11, speaker connected while the wired headphones played):
#   btif_av: state=Opened ... event=BTIF_AV_START_STREAM_REQ_EVT -> BTA_AvStart
#   bta_av_conn_failed: peer_addr=xx:xx:xx:xx:e2:41 open_status=0
#   bta_av_str_closed: ... open_status:3
#   btif_av: state=Opened ... event=BTA_AV_OPEN_EVT flags=0x4(PENDING_START)
#   btif_av: Unhandled event=BTA_AV_OPEN_EVT
#   BTAudioHalDeviceProxy: Start: ... state=STARTING failure
#   BTAudioHalStream: out_resume: state=STARTING NOT ready to resume?!  (repeats forever)
# Fix: handle BTA_AV_OPEN_EVT in the Opened state. If the re-open succeeded, resend a pending
# start. If it failed, the media channel is gone: answer a pending start with a failure (as the
# CLOSE event does), report the device as disconnected and go back to Idle, so Android stops
# routing audio to a dead stream and the device can connect again.
import sys

F = "/src/packages/modules/Bluetooth/system/btif/src/btif_av.cc"
MARK = "tb310fu fix018"
ANCHOR = ("    case BTA_AV_RECONFIG_EVT:\n"
          "      if (p_av->reconfig.status != BTA_AV_SUCCESS) {\n")
ADD = """    case BTA_AV_OPEN_EVT: {
      // tb310fu fix018: the stream was re-opened below btif while this peer is Opened.
      if (p_av->open.status == BTA_AV_SUCCESS) {
        log::warn("Peer {} : stream re-opened in Opened state, flags={}", peer_.PeerAddress(),
                  peer_.FlagsToString());
        if (peer_.CheckFlags(BtifAvPeer::kFlagPendingStart)) {
          BTA_AvStart(peer_.BtaHandle(), peer_.UseLatencyMode());
        }
        break;
      }
      log::warn("Peer {} : stream lost, re-open failed (status={}), disconnecting",
                peer_.PeerAddress(), p_av->open.status);
      btif_report_connection_state(peer_.PeerAddress(), BTAV_CONNECTION_STATE_DISCONNECTING,
                                   BtifStatus(), BTA_AV_SUCCESS,
                                   peer_.IsSource() ? A2dpType::kSink : A2dpType::kSource);
      if (peer_.CheckFlags(BtifAvPeer::kFlagPendingStart)) {
        log::warn("Peer {} : failed pending start request", peer_.PeerAddress());
        tBTA_AV_START av_start = {.chnl = p_av->open.chnl,
                                  .hndl = p_av->open.hndl,
                                  .status = BTA_AV_FAIL_STREAM,
                                  .initiator = true,
                                  .suspending = true};
        btif_a2dp_on_started(peer_.PeerAddress(), &av_start,
                             peer_.IsSource() ? A2dpType::kSink : A2dpType::kSource);
      } else if (peer_.IsActivePeer()) {
        btif_a2dp_on_stopped(nullptr, peer_.IsSource() ? A2dpType::kSink : A2dpType::kSource);
      }
      btif_report_connection_state(peer_.PeerAddress(), BTAV_CONNECTION_STATE_DISCONNECTED,
                                   BtifStatus(), BTA_AV_SUCCESS,
                                   peer_.IsSource() ? A2dpType::kSink : A2dpType::kSource);
      peer_.StateMachine().TransitionTo(BtifAvStateMachine::kStateIdle);
    } break;

"""

s = open(F).read()
if MARK in s:
    print("(018): already")
    sys.exit(0)
if s.count(ANCHOR) != 1:
    sys.exit("(018): FAIL anchor found %d times in %s" % (s.count(ANCHOR), F))
s = s.replace(ANCHOR, ADD + ANCHOR)
open(F, "w").write(s)
print("(018): btif_av Opened state handles BTA_AV_OPEN_EVT (re-open success/failure)")
