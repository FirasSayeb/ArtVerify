
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:lottie/lottie.dart';
import 'package:front/app_localizations.dart';

class Result extends StatefulWidget {
  final String message;
  final File image;

  const Result({
    super.key,
    required this.message,
    required this.image,
  });

  @override
  State<Result> createState() => _ResultState();
}

class _ResultState extends State<Result> {
  late String resultMessage;
  late String prediction;
  late bool isReal;

  @override
  void initState() {
    super.initState();
    readResult();
  }

  void readResult() {
    try {
      final data = jsonDecode(widget.message);

      if (data is Map) {
        prediction = (data['prediction'] ??
                data['result'] ??
                data['message'] ??
                'Unknown')
            .toString();
        resultMessage =
            (data['message'] ?? prediction).toString();
      } else {
        prediction = widget.message;
        resultMessage = widget.message;
      }
    } catch (e) {
      prediction = widget.message;
      resultMessage = widget.message;
    }

    final value = prediction.toLowerCase();

    isReal = value == 'real' ||
        value == 'authentic' ||
        value == 'original';
  }

  @override
  Widget build(BuildContext context) {
    final local = AppLocalizations.of(context)!;

    return Scaffold(
      backgroundColor: const Color(0xFFF8F9FD),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF8F9FD),
        elevation: 0,
        title: Text(
          local.translate('result_title'),
          style: const TextStyle(
            color: Color(0xFF252B48),
            fontWeight: FontWeight.bold,
          ),
        ),
        iconTheme: const IconThemeData(
          color: Color(0xFF252B48),
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              Text(
                local.translate('analyzed_image'),
                style: const TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF252B48),
                ),
              ),

              const SizedBox(height: 15),

              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: Image.file(
                  widget.image,
                  width: double.infinity,
                  height: 250,
                  fit: BoxFit.contain,
                ),
              ),

              const SizedBox(height: 25),

              Lottie.asset(
                'assets/animations/Result.json',
                height: 180,
                repeat: true,
              ),

              const SizedBox(height: 10),

              Text(
                isReal
                    ? local.translate('real_result')
                    : local.translate('fake_result'),
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                  color: isReal
                      ? Colors.green
                      : const Color(0xFFE05252),
                ),
              ),

              const SizedBox(height: 15),

              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(16),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.black.withOpacity(0.05),
                      blurRadius: 10,
                      offset: const Offset(0, 4),
                    ),
                  ],
                ),
                child: Text(
                  resultMessage,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 16,
                    color: Color(0xFF252B48),
                    height: 1.5,
                  ),
                ),
              ),

              const SizedBox(height: 30),

              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: () => Navigator.pop(context),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF635BDB),
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: Text(
                    local.translate('back_to_predict'),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
