# communication_logger.py - Communication tracking and logging
"""
Communication Logger - Milestone 1
Tracks and logs all communication activities between robots
"""

import time
from typing import List, Dict, Any

class CommunicationLogger:
    def __init__(self):
        self.communication_log = []
        self.event_log = []
        self.start_time = time.time()
    
    def log_robot_communication(self, group, message, epoch):
        """Log communication from robots within a group"""
        log_entry = {
            'timestamp': time.time(),
            'epoch': epoch,
            'type': 'ROBOT_COMM',
            'group': group,
            'message': message
        }
        self.communication_log.append(log_entry)
        print(f"[Epoch {epoch}] Group {group}: {message}")
    
    def log_event(self, event_type, description, epoch, **kwargs):
        """Log general simulation events"""
        log_entry = {
            'timestamp': time.time(),
            'epoch': epoch,
            'type': event_type,
            'description': description,
            **kwargs
        }
        self.event_log.append(log_entry)
        print(f"[Epoch {epoch}] {event_type}: {description}")
    
    def get_communication_report(self):
        """Generate comprehensive communication report"""
        group1_messages = [msg for msg in self.communication_log if msg.get('group') == 1]
        group2_messages = [msg for msg in self.communication_log if msg.get('group') == 2]
        
        report = {
            'total_communications': len(self.communication_log),
            'total_events': len(self.event_log),
            'group1_communications': len(group1_messages),
            'group2_communications': len(group2_messages),
            'simulation_duration': time.time() - self.start_time,
            'recent_communications': self.communication_log[-10:],  # Last 10 messages
            'recent_events': self.event_log[-10:],  # Last 10 events
            'communication_by_epoch': self._group_communications_by_epoch()
        }
        
        return report
    
    def _group_communications_by_epoch(self):
        """Group communications by epoch for analysis"""
        epoch_groups = {}
        
        for comm in self.communication_log:
            epoch = comm['epoch']
            if epoch not in epoch_groups:
                epoch_groups[epoch] = {'group1': 0, 'group2': 0, 'messages': []}
            
            if comm.get('group') == 1:
                epoch_groups[epoch]['group1'] += 1
            elif comm.get('group') == 2:
                epoch_groups[epoch]['group2'] += 1
            
            epoch_groups[epoch]['messages'].append(comm['message'])
        
        return epoch_groups
    
    def print_communication_summary(self):
        """Print summary of communications"""
        report = self.get_communication_report()
        
        print("\n=== COMMUNICATION SUMMARY ===")
        print(f"Total communications: {report['total_communications']}")
        print(f"Group 1 messages: {report['group1_communications']}")
        print(f"Group 2 messages: {report['group2_communications']}")
        print(f"Total events: {report['total_events']}")
        print(f"Simulation duration: {report['simulation_duration']:.2f} seconds")
        print("=============================\n")
    
    def reset(self):
        """Reset communication logger"""
        self.communication_log = []
        self.event_log = []
        self.start_time = time.time()