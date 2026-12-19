class RadioStation {
  final String id;
  final String name;
  final String streamUrl;
  final String? imageUrl;
  final String? description;
  final String? primaryColor;
  final String? website;

  const RadioStation({
    this.id = 'default',
    required this.name,
    required this.streamUrl,
    this.imageUrl,
    this.description,
    this.primaryColor,
    this.website,
  });

  factory RadioStation.fromJson(Map<String, dynamic> json) {
    return RadioStation(
      id: (json['id'] as String?) ?? 'default',
      name: (json['name'] as String?) ?? 'Radio Station',
      streamUrl: (json['streamUrl'] as String?) ?? 'http://localhost:8000/live',
      imageUrl: (json['logo'] as String?) ?? (json['imageUrl'] as String?),
      description: json['description'] as String?,
      primaryColor: json['primaryColor'] as String?,
      website: json['website'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'streamUrl': streamUrl,
      'imageUrl': imageUrl,
      'description': description,
      'primaryColor': primaryColor,
      'website': website,
    };
  }
}