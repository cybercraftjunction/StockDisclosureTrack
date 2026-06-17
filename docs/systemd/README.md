# StockTracker Systemd Timer Setup

## Install

```bash
# Edit paths in service file first
vim docs/systemd/stocktracker-sync.service

# Copy files to systemd
sudo cp docs/systemd/stocktracker-sync.service /etc/systemd/system/
sudo cp docs/systemd/stocktracker-sync.timer /etc/systemd/system/

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable stocktracker-sync.timer
sudo systemctl start stocktracker-sync.timer

# Verify
sudo systemctl list-timers | grep stocktracker
sudo systemctl status stocktracker-sync.timer
```

## Manual Run

```bash
sudo systemctl start stocktracker-sync.service
sudo journalctl -u stocktracker-sync.service -f
```

## Uninstall

```bash
sudo systemctl stop stocktracker-sync.timer
sudo systemctl disable stocktracker-sync.timer
sudo rm /etc/systemd/system/stocktracker-sync.{service,timer}
sudo systemctl daemon-reload
```
