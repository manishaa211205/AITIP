# Flutter client setup

This ZIP contains the application source (`lib/`) and dependency file (`pubspec.yaml`). Generate standard platform wrappers once on your machine:

```bash
flutter create .
flutter pub get
flutter run -d chrome
```

For an Android emulator, change `baseUrl` in `lib/services/api_service.dart` to `http://10.0.2.2:8000`. For a physical phone, use your computer's LAN IP and ensure firewall/network access is configured.
