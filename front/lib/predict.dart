
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:front/app_localizations.dart';
import 'package:front/history.dart';
import 'package:front/result.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:image_picker/image_picker.dart';
import 'package:lottie/lottie.dart';

import 'home.dart';

class Predict extends StatefulWidget {
  const Predict({super.key});

  @override
  State<Predict> createState() => _PredictState();
}

class _PredictState extends State<Predict> {
  String? email;
  File? selectedImage;

  bool isLoading = false;

  final ImagePicker picker = ImagePicker();

  @override
  void initState() {
    super.initState();
    readData();
  }

  // Read user email from SharedPreferences
  Future<void> readData() async {
    final SharedPreferences prefs =
        await SharedPreferences.getInstance();

    if (!mounted) return;

    setState(() {
      email = prefs.getString('email');
    });
  }

  
Future<void> selectImage() async {
  try {
    debugPrint("Opening image picker...");

    final XFile? image = await picker.pickImage(
      source: ImageSource.gallery,
      imageQuality: 85,
    );

    if (image == null) {
      debugPrint("No image selected");
      return;
    }

    debugPrint("Image selected: ${image.path}");

    if (!mounted) return;

    setState(() {
      selectedImage = File(image.path);
    });
  } catch (e) {
    debugPrint("Image picker error: $e");

    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text("Image selection failed: $e"),
      ),
    );
  }
}


  // Predict image
 Future<void> predictImage() async {
  if (selectedImage == null) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text("Please select an image first")),
    );
    return;
  }

  setState(() {
    isLoading = true;
  });

  try {
    // Get the logged-in user's email
    final prefs = await SharedPreferences.getInstance();
    final userEmail = prefs.getString('email');

    if (userEmail == null || userEmail.isEmpty) {
      throw Exception("User email not found. Please log in again.");
    }

    // Create multipart request
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('http://10.0.2.2:5000/predict'),
    );

    // Add email
    request.fields['email'] = userEmail;

    // Add image
    request.files.add(
      await http.MultipartFile.fromPath(
        'image',
        selectedImage!.path,
      ),
    );

    // Send request
    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    debugPrint("Status: ${response.statusCode}");
    debugPrint("Response: ${response.body}");

    if (!mounted) return;

    if (response.statusCode == 200) {
      Navigator.push(
  context,
  MaterialPageRoute(
    builder: (context) => Result(
      message: response.body,
      image: selectedImage!,
    ),
  ),
);

    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Prediction failed: ${response.body}")),
      );
    }
  } catch (e) {
    debugPrint("Prediction error: $e");

    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text("Error: $e")),
    );
  } finally {
    if (mounted) {
      setState(() {
        isLoading = false;
      });
    }
  }
}

  // Logout
  Future<void> logout() async {
    final SharedPreferences prefs =
        await SharedPreferences.getInstance();

    await prefs.clear();

    if (!mounted) return;

    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(
        builder: (context) => const Home(),
      ),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final local = AppLocalizations.of(context)!;

    return Scaffold(
      backgroundColor: const Color(0xFFF8F9FD),

      // AppBar
      appBar: AppBar(
        backgroundColor: const Color(0xFFF8F9FD),
        title: Text(local.translate('predict')),
        centerTitle: true,
      ),

      // Drawer
      drawer: Drawer(
        backgroundColor: Colors.white,
        child: Column(
          children: [
            UserAccountsDrawerHeader(
              decoration: const BoxDecoration(
                color: Color(0xFF635BDB),
              ),
              accountName: Text(
                email ?? local.translate('user'),
              ),
              accountEmail: Text(
                local.translate('welcome'),
              ),
              currentAccountPicture: const CircleAvatar(
                backgroundColor: Colors.white,
                child: Icon(
                  Icons.person,
                  size: 35,
                  color: Color(0xFF635BDB),
                ),
              ),
            ),

            // Predict
            ListTile(
              leading: const Icon(
                Icons.image_search,
                color: Color(0xFF635BDB),
              ),
              title: Text(local.translate('predict')),
              selected: true,
              onTap: () {
                Navigator.pop(context);
              },
            ),

            // History
            ListTile(
              leading: const Icon(
                Icons.history,
                color: Color(0xFF635BDB),
              ),
              title: Text(local.translate('history')),
              onTap: () {
                Navigator.pop(context);

                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (context) => const History(),
                  ),
                );
              },
            ),

            const Spacer(),

            const Divider(),

            // Logout
            ListTile(
              leading: const Icon(
                Icons.logout,
                color: Colors.red,
              ),
              title: Text(
                local.translate('logout'),
                style: const TextStyle(
                  color: Colors.red,
                ),
              ),
              onTap: logout,
            ),

            const SizedBox(height: 15),
          ],
        ),
      ),

      // Main body
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 25),
          child: Column(
            children: [
              const SizedBox(height: 20),

              // Lottie animation
              Lottie.asset(
                'assets/animations/uploading.json',
                height: 200,
                fit: BoxFit.contain,
              ),

              const SizedBox(height: 15),

              // Title
              Text(
                local.translate('analyze_artwork'),
                style: const TextStyle(
                  fontSize: 26,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF252B48),
                ),
                textAlign: TextAlign.center,
              ),

              const SizedBox(height: 10),

              // Description
              Text(
                local.translate('predict_description'),
                style: const TextStyle(
                  fontSize: 15,
                  color: Colors.grey,
                ),
                textAlign: TextAlign.center,
              ),

              const SizedBox(height: 30),

              // Image preview
              Container(
                width: double.infinity,
                height: 250,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: Colors.grey.shade300,
                  ),
                ),
                child: selectedImage == null
                    ? Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          const Icon(
                            Icons.image_outlined,
                            size: 65,
                            color: Colors.grey,
                          ),
                          const SizedBox(height: 10),
                          Text(
                            local.translate('no_image_selected'),
                            style: const TextStyle(
                              color: Colors.grey,
                            ),
                          ),
                        ],
                      )
                    : ClipRRect(
                        borderRadius: BorderRadius.circular(12),
                        child: Image.file(
                          selectedImage!,
                          fit: BoxFit.contain,
                        ),
                      ),
              ),

              const SizedBox(height: 20),

              // Select image button
              SizedBox(
                width: double.infinity,
                height: 52,
                child: OutlinedButton.icon(
                  onPressed: selectImage,
                  icon: const Icon(Icons.upload_file),
                  label: Text(
                    local.translate('choose_image'),
                  ),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: const Color(0xFF635BDB),
                    side: const BorderSide(
                      color: Color(0xFF635BDB),
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                ),
              ),

              const SizedBox(height: 20),

              // Predict button
              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton.icon(
                  onPressed: predictImage,
                  icon: const Icon(Icons.auto_awesome),
                  label: Text(
                    local.translate('predict'),
                    style: const TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF635BDB),
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                ),
              ),

              const SizedBox(height: 30),
            ],
          ),
        ),
      ),
    );
  }
}

