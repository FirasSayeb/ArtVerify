
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:front/app_localizations.dart';
import 'package:lottie/lottie.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class History extends StatefulWidget {
  const History({super.key});

  @override
  State<History> createState() => _HistoryState();
}

class _HistoryState extends State<History> {
  List<dynamic> historyList = [];

  bool isLoading = true;
  String? errorMessage;
  String res='';

  static const String baseUrl = 'http://10.0.2.2:5000';

  @override
  void initState() {
    super.initState();
    fetchHistory();
  }

  Future<void> fetchHistory() async {
    setState(() {
      isLoading = true;
      errorMessage = null;
    });

    try {
      final prefs = await SharedPreferences.getInstance();
      final email = prefs.getString('email');

      if (email == null || email.isEmpty) {
        throw Exception('User email not found. Please log in again.');
      }

      final uri = Uri.parse('$baseUrl/history').replace(
        queryParameters: {'email': email},
      );

      final response = await http.get(uri);

      debugPrint('History status: ${response.statusCode}');
      debugPrint('History response: ${response.body}');

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);

        if (!mounted) return;

        setState(() {
          historyList = data is List ? data : [];
          isLoading = false;
        });
      } else {
        throw Exception('Server error: ${response.body}');
      }
    } catch (e) {
      debugPrint('History error: $e');

      if (!mounted) return;

      setState(() {
        errorMessage = e.toString();
        isLoading = false;
      });
    }
  }

  // Convert a database image path into a URL accessible by the emulator.
  String getImageUrl(dynamic image) {
    if (image == null || image.toString().isEmpty) {
      return '';
    }

    String path = image.toString().trim();

    // If the backend already returns a URL.
    if (path.startsWith('http://') || path.startsWith('https://')) {
      path = path.replaceFirst(
        'http://127.0.0.1:5000',
        baseUrl,
      );
      path = path.replaceFirst(
        'http://localhost:5000',
        baseUrl,
      );
      return path;
    }

    // Handle Windows paths such as C:\...\uploads\image.jpg.
    path = path.replaceAll('\\', '/');

    // Extract the filename.
    final filename = path.split('/').last;

    // Build the Flask upload URL.
    return '$baseUrl/uploads/${Uri.encodeComponent(filename)}';
  }

  // Convert JSON messages into readable text.
  String getDisplayMessage(dynamic value) {
    if (value == null) return 'No result available';

    String message = value.toString();

    try {
      final decoded = jsonDecode(message);

      if (decoded is Map) {
        final readableMessage = decoded['message'];

        if (readableMessage != null &&
            readableMessage.toString().isNotEmpty) {
          return readableMessage.toString();
        }

        final prediction = decoded['prediction'] ??
            decoded['result'];

        if (prediction != null) {
          return prediction.toString().toLowerCase() == 'real'
              ? res='real'
              : res='fake';
        }
      }

      if (decoded is String) {
        return decoded;
      }
    } catch (_) {
      // The database value is already plain text.
    }

    return message;
  }

  bool isRealArtwork(dynamic value) {
    String message = getDisplayMessage(value).toLowerCase();

    return message.contains('real') ||
        message.contains('authentic') ||
        message.contains('original');
  }

  Widget buildLottie() {
    return Lottie.asset(
      'assets/animations/History.json',
      height: 150,
      fit: BoxFit.contain,
      repeat: true,
      errorBuilder: (context, error, stackTrace) {
        debugPrint('Lottie error: $error');
        return const SizedBox(
          height: 150,
          child: Icon(
            Icons.history,
            size: 70,
            color: Color(0xFF635BDB),
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final local = AppLocalizations.of(context)!;

    return Scaffold(
      backgroundColor: const Color(0xFFF8F9FD),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF8F9FD),
        elevation: 0,
        centerTitle: true,
        title: Text(
          local.translate('history'),
          style: const TextStyle(
            color: Color(0xFF252B48),
            fontWeight: FontWeight.bold,
          ),
        ),
        iconTheme: const IconThemeData(
          color: Color(0xFF252B48),
        ),
        actions: [
          IconButton(
            onPressed: fetchHistory,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),

      body: SafeArea(
        child: Column(
          children: [
            // Lottie is always displayed.
            const SizedBox(height: 5),
            buildLottie(),

            Text(
              local.translate('history_title'),
              style: const TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.bold,
                color: Color(0xFF252B48),
              ),
            ),

            const SizedBox(height: 15),

            Expanded(
              child: isLoading
                  ? const Center(
                      child: CircularProgressIndicator(
                        color: Color(0xFF635BDB),
                      ),
                    )
                  : errorMessage != null
                      ? Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                const Icon(
                                  Icons.error_outline,
                                  size: 50,
                                  color: Colors.red,
                                ),
                                const SizedBox(height: 15),
                                Text(
                                  errorMessage!,
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(
                                    color: Colors.grey,
                                  ),
                                ),
                                const SizedBox(height: 20),
                                ElevatedButton(
                                  onPressed: fetchHistory,
                                  child: const Text('Retry'),
                                ),
                              ],
                            ),
                          ),
                        )
                      : historyList.isEmpty
                          ? Center(
                              child: Padding(
                                padding: const EdgeInsets.all(24),
                                child: Text(
                                  local.translate('history_empty'),
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(
                                    fontSize: 16,
                                    color: Colors.grey,
                                    height: 1.5,
                                  ),
                                ),
                              ),
                            )
                          : RefreshIndicator(
                              onRefresh: fetchHistory,
                              color: const Color(0xFF635BDB),
                              child: ListView.builder(
                                padding: const EdgeInsets.all(16),
                                itemCount: historyList.length,
                                itemBuilder: (context, index) {
                                  final item = historyList[index];

                                  final message = getDisplayMessage(
                                    item['message'],
                                  );

                                  final imageUrl = getImageUrl(
                                    item['image'],
                                  );

                                  final isReal = isRealArtwork(
                                    item['message'],
                                  );

                                  return Card(
                                    color: Colors.white,
                                    elevation: 2,
                                    margin: const EdgeInsets.only(
                                      bottom: 18,
                                    ),
                                    shape: RoundedRectangleBorder(
                                      borderRadius:
                                          BorderRadius.circular(16),
                                    ),
                                    clipBehavior: Clip.antiAlias,
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        // Artwork image.
                                        if (imageUrl.isNotEmpty)
                                          Image.network(
                                            imageUrl,
                                            width: double.infinity,
                                            height: 210,
                                            fit: BoxFit.cover,
                                            loadingBuilder: (
                                              context,
                                              child,
                                              loadingProgress,
                                            ) {
                                              if (loadingProgress == null) {
                                                return child;
                                              }

                                              return Container(
                                                height: 210,
                                                color: Colors.grey.shade200,
                                                child: const Center(
                                                  child:
                                                      CircularProgressIndicator(),
                                                ),
                                              );
                                            },
                                            errorBuilder: (
                                              context,
                                              error,
                                              stackTrace,
                                            ) {
                                              debugPrint(
                                                'Image error: $error',
                                              );
                                              debugPrint(
                                                'Image URL: $imageUrl',
                                              );

                                              return Container(
                                                height: 210,
                                                width: double.infinity,
                                                color: Colors.grey.shade200,
                                                child:  Column(
                                                  mainAxisAlignment:
                                                      MainAxisAlignment.center,
                                                  children: [
                                                    Icon(
                                                      Icons.broken_image,
                                                      size: 55,
                                                      color: Colors.grey,
                                                    ),
                                                    SizedBox(height: 8),
                                                    Text(
                                                      local.translate('image_unavailable'),
                                                      style: TextStyle(
                                                        color: Colors.grey,
                                                      ),
                                                    ),
                                                  ],
                                                ),
                                              );
                                            },
                                          )
                                        else
                                          Container(
                                            height: 210,
                                            width: double.infinity,
                                            color: Colors.grey.shade200,
                                            child: const Icon(
                                              Icons.image_not_supported,
                                              size: 55,
                                              color: Colors.grey,
                                            ),
                                          ),

                                        Padding(
                                          padding: const EdgeInsets.all(16),
                                          child: Column(
                                            crossAxisAlignment:
                                                CrossAxisAlignment.start,
                                            children: [
                                              Row(
                                                children: [
                                                  Icon(
                                                    isReal
                                                        ? Icons.verified
                                                        : Icons.warning_amber,
                                                    color: isReal
                                                        ? Colors.green
                                                        : Colors.red,
                                                  ),
                                                  const SizedBox(width: 8),
                                                  Expanded(
                                                    child: Text(
                                                      local.translate(message),
                                                      style: TextStyle(
                                                        fontSize: 16,
                                                        fontWeight:
                                                            FontWeight.bold,
                                                        color: isReal
                                                            ? Colors.green
                                                            : Colors.red,
                                                      ),
                                                    ),
                                                  ),
                                                ],
                                              ),
                                              const SizedBox(height: 8),
                                              Text(
                                                'ID: ${item['id']}',
                                                style: const TextStyle(
                                                  color: Colors.grey,
                                                  fontSize: 13,
                                                ),
                                              ),
                                            ],
                                          ),
                                        ),
                                      ],
                                    ),
                                  );
                                },
                              ),
                            ),
            ),
          ],
        ),
      ),
    );
  }
}
