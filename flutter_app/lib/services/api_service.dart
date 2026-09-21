import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;

class ApiService {
  // Android emulator: http://10.0.2.2:8000
  static const baseUrl=String.fromEnvironment('AITIP_API',defaultValue:'http://127.0.0.1:8000');

  static Future<Map<String,dynamic>> _jsonPost(String path, Map<String,dynamic> body) async {
    final r=await http.post(Uri.parse('$baseUrl$path'),headers:{'Content-Type':'application/json'},body:jsonEncode(body));
    if(r.statusCode>=400) throw Exception(r.body);
    return jsonDecode(r.body);
  }

  static Future<Map<String,dynamic>> scanUrl(String url) => _jsonPost('/api/v1/scan/url', {'url':url});
  static Future<Map<String,dynamic>> scanMessage(String text) => _jsonPost('/api/v1/scan/message', {'text':text});

  static Future<Map<String,dynamic>> _upload(String path, Uint8List bytes, String filename) async {
    final req=http.MultipartRequest('POST',Uri.parse('$baseUrl$path'));
    req.files.add(http.MultipartFile.fromBytes('file',bytes,filename:filename));
    final streamed=await req.send();
    final r=await http.Response.fromStream(streamed);
    if(r.statusCode>=400) throw Exception(r.body);
    return jsonDecode(r.body);
  }

  static Future<Map<String,dynamic>> scanFile(Uint8List bytes,String filename)=>_upload('/api/v1/scan/file',bytes,filename);
  static Future<Map<String,dynamic>> scanQr(Uint8List bytes,String filename)=>_upload('/api/v1/scan/qr',bytes,filename);
  static Future<Map<String,dynamic>> submitFeedback(String scanId,String label,{String? analyst}) => _jsonPost('/api/v1/feedback', {'scan_id':scanId,'verified_label':label,'analyst':analyst});
}
